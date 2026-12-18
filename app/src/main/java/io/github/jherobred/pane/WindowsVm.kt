
package io.github.jherobred.pane

import android.app.ActivityManager
import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

/** One Windows 11 ARM64 machine: its files, its QEMU command line and its unattended setup. */
object WindowsVm {
    enum class Edition(val label: String, val key: String) {
        HOME("Home", "YTMG3-N6DKC-DKB77-7M9GH-8HVX7"),
        PRO("Pro", "VK7JG-NPHTM-C97JM-9MPGT-3V66T"),
    }

    data class Settings(val ramMb: Int, val cpus: Int)

    fun dir(ctx: Context) = File(ctx.filesDir, "vms/windows11")
    private fun prefs(ctx: Context) =
        ctx.getSharedPreferences("windows11", Context.MODE_PRIVATE)

    fun isCreated(ctx: Context) = File(dir(ctx), "disk.qcow2").exists()
    fun isInstalled(ctx: Context) =
        prefs(ctx).getBoolean("installed", false)

    fun markInstalled(ctx: Context) =
        prefs(ctx).edit().putBoolean("installed", true).apply()

    private fun iso(ctx: Context) =
        prefs(ctx).getString("iso", null)?.let(::File)?.takeIf { it.exists() }

    fun settings(ctx: Context): Settings {
        val am = ctx.getSystemService(ActivityManager::class.java)
        val totalMb =
            ActivityManager.MemoryInfo().also(am::getMemoryInfo).totalMem shr 20

        val ram = when {
            totalMb >= 11_000 -> 6144
            totalMb >= 7_000 -> 4096
            else -> 3072
        }

        val p = prefs(ctx)
        return Settings(
            p.getInt("ram", ram),
            p.getInt(
                "cpus",
                Runtime.getRuntime().availableProcessors().coerceAtMost(4)
            )
        )
    }

    fun save(ctx: Context, s: Settings) =
        prefs(ctx).edit()
            .putInt("ram", s.ramMb)
            .putInt("cpus", s.cpus)
            .apply()

    fun isDiskFresh(ctx: Context) =
        File(dir(ctx), "disk.qcow2").length() < (200L shl 20)

    private const val PREF_FIRMWARE_INITIALIZED = "firmware_initialized"

    /** Reset old, empty VMs at most once; never overwrite UEFI NVRAM on every app launch. */
    fun resetFirmware(ctx: Context) {
        val p = prefs(ctx)
        if (p.getBoolean(PREF_FIRMWARE_INITIALIZED, false)) return

        val source = File(Engine.root(ctx), "usr/share/qemu/edk2-arm-vars.fd")
        check(source.isFile) { "The UEFI variable template is missing: ${source.path}" }
        source.copyTo(File(dir(ctx), "vars.fd"), overwrite = true)
        p.edit().putBoolean(PREF_FIRMWARE_INITIALIZED, true).apply()
    }

    suspend fun create(
        ctx: Context,
        iso: File,
        edition: Edition,
        user: String,
        password: String
    ) = withContext(Dispatchers.IO) {
        val dir = dir(ctx)
        val existingDisk = File(dir, "disk.qcow2")
        require(!existingDisk.exists()) {
            "A Windows virtual disk already exists. Pane kept it untouched; continue the existing setup instead."
        }
        require(iso.isFile && iso.canRead()) { "The Windows ISO is missing or cannot be read." }

        dir.mkdirs()
        val setupDir = File(dir, "setup")
        if (setupDir.exists()) Engine.deleteTree(setupDir)
        setupDir.mkdirs()

        // Persist the ISO before creating the disk. If setup-disc creation is interrupted,
        // the existing VM can still find its Windows installer on the next launch.
        prefs(ctx).edit()
            .putString("iso", iso.canonicalPath)
            .putBoolean("installed", false)
            .apply()

        File(setupDir, "autounattend.xml").writeText(
            unattend(edition, user, password, language(iso.name))
        )

        File(Engine.root(ctx), "usr/share/qemu/edk2-arm-vars.fd")
            .copyTo(File(dir, "vars.fd"), overwrite = true)
        prefs(ctx).edit().putBoolean(PREF_FIRMWARE_INITIALIZED, true).apply()

        // Build the installer media before creating the final disk. If ISO preparation fails,
        // the user can retry without being left with a half-created disk that blocks setup.
        prepareSetupDisc(ctx)

        // Create into a temporary file and atomically publish it only after qemu-img succeeds.
        // A stale temporary file is safe to replace; disk.qcow2 is never overwritten.
        val stagingDisk = File(dir, "disk.qcow2.creating")
        stagingDisk.delete()
        try {
            Engine.run(
                Engine.proot(
                    ctx,
                    listOf(
                        "qemu-img", "create", "-f", "qcow2",
                        stagingDisk.path, "128G"
                    ),
                    listOf(dir.path)
                )
            )
            check(stagingDisk.isFile && stagingDisk.length() > 0L) {
                "QEMU did not create a valid temporary virtual disk."
            }
            check(stagingDisk.renameTo(existingDisk)) {
                "Could not finalize the new virtual disk. The existing Windows disk was not changed."
            }
        } catch (e: Exception) {
            stagingDisk.delete()
            throw e
        }
    }

    fun prepareSetupDisc(ctx: Context) {
        val d = dir(ctx)
        val setup = File(d, "setup")

        Engine.deleteTree(File(setup, "\$WinPEDriver\$"))
        Engine.deleteTree(File(setup, "Drivers"))

        val drivers = File(setup, "Drivers/NetKVM").apply {
            mkdirs()
        }

        for (name in ctx.assets.list("drivers/NetKVM").orEmpty()) {
            ctx.assets.open("drivers/NetKVM/$name").use { input ->
                File(drivers, name).outputStream().use(input::copyTo)
            }
        }

        val xml = File(setup, "autounattend.xml")
        xml.writeText(
            xml.readText().replace("\$WinPEDriver\$", "Drivers")
        )

        File(d, "setup.iso").delete()

        Engine.run(
            Engine.proot(
                ctx,
                listOf(
                    "xorriso", "-as", "mkisofs", "-quiet",
                    "-J", "-R", "-V", "PANE_SETUP",
                    "-o", "${d.path}/setup.iso", setup.path
                ),
                listOf(d.path)
            )
        )
    }

    fun delete(ctx: Context) {
        Engine.deleteTree(dir(ctx))
        prefs(ctx).edit().clear().apply()
    }

    fun binds(ctx: Context) = listOf(dir(ctx).path, "/storage")

    fun qemuArgs(ctx: Context): List<String> {
        val s = settings(ctx)
        val d = dir(ctx).path
        val tb = if (s.ramMb >= 6144) 512 else 256

        val args = mutableListOf(
            "qemu-system-aarch64",
            "-name", "Windows 11",
            "-M", "virt,gic-version=3",
            "-accel", "tcg,thread=multi,tb-size=$tb",
            "-cpu", "max,pauth-impdef=on",
            "-smp", "${s.cpus}",
            "-m", "${s.ramMb}M",

            "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/qemu/edk2-aarch64-code.fd",
            "-drive", "if=pflash,format=raw,file=$d/vars.fd",

            "-rtc", "base=localtime",
            "-device", "ramfb",

            "-device", "qemu-xhci",
            "-device", "usb-kbd",
            "-device", "usb-tablet",

            "-audiodev", "none,id=snd",
            "-device", "usb-audio,audiodev=snd",

            "-drive", "if=none,id=disk,format=qcow2,file=$d/disk.qcow2,cache=writeback,discard=unmap,detect-zeroes=unmap",
            "-device", "nvme,drive=disk,serial=pane0",

            "-nic", "user,model=virtio-net-pci",
            "-vnc", "unix:$d/vnc.sock,audiodev=snd",
            "-qmp", "unix:$d/qmp.sock,server=on,wait=off",
            "-monitor", "none",
            "-serial", "none",
        )

        // Installer media is needed only until the user confirms the first Windows desktop.
        // Removing both CD images on later boots prevents re-entering Windows Setup.
        if (!isInstalled(ctx)) {
            iso(ctx)?.let {
                // Keep this as USB storage, but do not set bootindex: EDK2 on ARM can
                // drop the installer from its boot list when a bootindex hint is supplied.
                args += listOf(
                    "-drive",
                    "if=none,id=install,format=raw,media=cdrom,readonly=on,file=${it.path}",
                    "-device",
                    "usb-storage,drive=install"
                )
            }

            if (File(d, "setup.iso").exists()) {
                args += listOf(
                    "-drive", "if=none,id=setup,format=raw,media=cdrom,readonly=on,file=$d/setup.iso",
                    "-device", "usb-storage,drive=setup"
                )
            }
        }

        return args
    }

    private fun language(isoName: String): String? {
        val n = isoName.lowercase()

        return listOf(
            "englishinternational" to "en-GB",
            "english" to "en-US",
            "spanish" to "es-ES",
            "french" to "fr-FR",
            "german" to "de-DE",
            "italian" to "it-IT",
            "portuguese" to "pt-BR",
            "japanese" to "ja-JP",
            "korean" to "ko-KR",
        ).firstOrNull { n.contains(it.first) }?.second
    }

    private fun unattend(
        edition: Edition,
        user: String,
        password: String,
        lang: String?
    ): String {
        fun esc(s: String) = s
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\"", "&quot;")

        val tz = android.icu.util.TimeZone.getWindowsID(
            java.util.TimeZone.getDefault().id
        ) ?: "UTC"

        val c =
            """processorArchitecture="arm64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS""""

        val intl = lang?.let {
            """<InputLocale>0409:00000409</InputLocale><SystemLocale>$it</SystemLocale><UILanguage>$it</UILanguage><UserLocale>$it</UserLocale>"""
        }

        val bypass = listOf(
            "BypassTPMCheck",
            "BypassSecureBootCheck",
            "BypassRAMCheck",
            "BypassCPUCheck",
            "BypassStorageCheck"
        ).mapIndexed { i, v ->
            """<RunSynchronousCommand wcm:action="add"><Order>${i + 1}</Order><Path>reg add HKLM\SYSTEM\Setup\LabConfig /v $v /t REG_DWORD /d 1 /f</Path></RunSynchronousCommand>"""
        }.joinToString("")

        val firstLogon = listOf(
            """cmd /c for %d in (D E F G H I J K L M N O P Q R S T U V W Y Z) do @if exist "%d:\Drivers\NetKVM" pnputil /add-driver "%d:\Drivers\*.inf" /subdirs /install""",
            "powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS PBUTTONACTION 3",
            "powercfg /setactive SCHEME_CURRENT",
        ).mapIndexed { i, cmd ->
            """<SynchronousCommand wcm:action="add"><Order>${i + 1}</Order><CommandLine>${esc(cmd)}</CommandLine></SynchronousCommand>"""
        }.joinToString("")

        val pw =
            """<Password><Value>${esc(password)}</Value><PlainText>true</PlainText></Password>"""

        return """<?xml version="1.0" encoding="utf-8"?>
<unattend xmlns="urn:schemas-microsoft-com:unattend" xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
<settings pass="windowsPE">
${intl?.let { """<component name="Microsoft-Windows-International-Core-WinPE" $c><SetupUILanguage><UILanguage>$lang</UILanguage></SetupUILanguage>$it</component>""" } ?: ""}
<component name="Microsoft-Windows-Setup" $c>
<RunSynchronous>$bypass</RunSynchronous>
<DiskConfiguration><Disk wcm:action="add"><DiskID>0</DiskID><WillWipeDisk>true</WillWipeDisk><CreatePartitions>
<CreatePartition wcm:action="add"><Order>1</Order><Type>EFI</Type><Size>300</Size></CreatePartition>
<CreatePartition wcm:action="add"><Order>2</Order><Type>MSR</Type><Size>16</Size></CreatePartition>
<CreatePartition wcm:action="add"><Order>3</Order><Type>Primary</Type><Extend>true</Extend></CreatePartition>
</CreatePartitions><ModifyPartitions>
<ModifyPartition wcm:action="add"><Order>1</Order><PartitionID>1</PartitionID><Label>System</Label><Format>FAT32</Format></ModifyPartition>
<ModifyPartition wcm:action="add"><Order>2</Order><PartitionID>3</PartitionID><Label>Windows</Label><Letter>C</Letter><Format>NTFS</Format></ModifyPartition>
</ModifyPartitions></DiskConfiguration>
<ImageInstall><OSImage><InstallTo><DiskID>0</DiskID><PartitionID>3</PartitionID></InstallTo></OSImage></ImageInstall>
<UserData><AcceptEula>true</AcceptEula><ProductKey><Key>${edition.key}</Key><WillShowUI>OnError</WillShowUI></ProductKey></UserData>
</component>
</settings>
<settings pass="oobeSystem">
${intl?.let { """<component name="Microsoft-Windows-International-Core" $c>$it</component>""" } ?: ""}
<component name="Microsoft-Windows-Shell-Setup" $c>
<OOBE><HideEULAPage>true</HideEULAPage><HideOEMRegistrationScreen>true</HideOEMRegistrationScreen><HideOnlineAccountScreens>true</HideOnlineAccountScreens><HideWirelessSetupInOOBE>true</HideWirelessSetupInOOBE><ProtectYourPC>1</ProtectYourPC></OOBE>
<UserAccounts><LocalAccounts><LocalAccount wcm:action="add"><Name>${esc(user)}</Name><Group>Administrators</Group>$pw</LocalAccount></LocalAccounts></UserAccounts>
<AutoLogon><Enabled>true</Enabled><LogonCount>1</LogonCount><Username>${esc(user)}</Username>$pw</AutoLogon>
<FirstLogonCommands>$firstLogon</FirstLogonCommands>
<TimeZone>${esc(tz)}</TimeZone>
</component>
</settings>
</unattend>
"""
    }
}
