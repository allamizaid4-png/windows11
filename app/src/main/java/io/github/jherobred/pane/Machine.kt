
package io.github.jherobred.pane

import android.app.Activity
import android.view.WindowManager
import android.view.inputmethod.InputMethodManager
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import kotlinx.coroutines.delay
import java.io.File

@Composable
fun MachineScreen(onHome: () -> Unit) {
    val ctx = LocalContext.current
    val vm by VmService.state.collectAsState()
    var view by remember { mutableStateOf<VncView?>(null) }
    var booted by remember { mutableStateOf(false) }
    var bar by remember { mutableStateOf(true) }
    var keysRow by remember { mutableStateOf(false) }
    var powerMenu by remember { mutableStateOf(false) }
    var keyboard by remember { mutableStateOf(false) }
    var trackpad by remember { mutableStateOf(true) }
    var sticky by remember { mutableStateOf(emptySet<Int>()) }
    var installed by remember { mutableStateOf(WindowsVm.isInstalled(ctx)) }
    var confirmInstalled by rememberSaveable { mutableStateOf(false) }

    FullScreen()

    LaunchedEffect(vm) {
        if (vm is VmState.Stopped) {
            delay(400)
            onHome()
        }
    }

    LaunchedEffect(bar, keysRow, powerMenu) {
        if (bar && !keysRow && !powerMenu) {
            delay(6000)
            bar = false
        }
    }

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        AndroidView(
            factory = { c ->
                VncView(c).apply {
                    onFirstFrame = { booted = true }
                    onStickyChanged = { sticky = it }
                    connect(File(WindowsVm.dir(c), "vnc.sock").path)
                    view = this
                    requestFocus()
                }
            },
            update = { it.trackpad = trackpad },
            modifier = Modifier.fillMaxSize().imePadding(),
        )

        AnimatedVisibility(
            !booted || vm is VmState.Failed,
            enter = fadeIn(),
            exit = fadeOut(tween(900))
        ) {
            Screen {
                Column(
                    Modifier.align(Alignment.Center).padding(32.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    if (vm is VmState.Failed) {
                        FailurePanel((vm as VmState.Failed).log, onHome)
                    } else {
                        BootLoader()
                        Spacer(Modifier.height(28.dp))
                        AnimatedContent(
                            if (vm is VmState.Running) "Booting Windows 11" else "Starting the engine",
                            transitionSpec = {
                                (slideInVertically { it } + fadeIn()) togetherWith
                                    (slideOutVertically { -it } + fadeOut())
                            },
                            label = "status",
                        ) {
                            Text(
                                it,
                                color = Pane.Ink,
                                fontSize = 20.sp,
                                fontWeight = FontWeight.Light
                            )
                        }
                        Spacer(Modifier.height(8.dp))
                        Text(
                            "Windows is emulated on this device, so the first screen can take a minute.",
                            color = Pane.Faint,
                            fontSize = 14.sp,
                        )
                    }
                }
            }
        }

        Column(
            Modifier.align(Alignment.TopCenter)
                .safeDrawingPadding()
                .padding(top = 8.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            AnimatedVisibility(
                bar,
                enter = slideInVertically { -it } + fadeIn(),
                exit = slideOutVertically { -it } + fadeOut()
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Row(
                        Modifier.glass(RoundedCornerShape(24.dp), strong = true).padding(6.dp),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        IconChip(Glyphs.Back) { onHome() }

                        IconChip(Glyphs.Keyboard, active = keyboard) {
                            val v = view ?: return@IconChip
                            val imm = ctx.getSystemService(InputMethodManager::class.java)
                            keyboard = !keyboard
                            if (keyboard) {
                                v.requestFocus()
                                imm.showSoftInput(v, 0)
                            } else {
                                imm.hideSoftInputFromWindow(v.windowToken, 0)
                            }
                        }

                        IconChip(
                            if (trackpad) Glyphs.Trackpad else Glyphs.Touch,
                            active = !trackpad
                        ) {
                            trackpad = !trackpad
                        }

                        IconChip(Glyphs.Keys, active = keysRow) {
                            keysRow = !keysRow
                            powerMenu = false
                        }

                        IconChip(Glyphs.Power, active = powerMenu) {
                            powerMenu = !powerMenu
                            keysRow = false
                        }
                    }

                    Text(
                        if (trackpad)
                            "Trackpad: drag to move, tap to click, two fingers to scroll or right-click"
                        else
                            "Touch: tap to click, hold to right-click, drag to drag",
                        color = Pane.Dim,
                        fontSize = 12.sp,
                        modifier = Modifier.padding(top = 6.dp),
                    )

                    AnimatedVisibility(
                        keysRow,
                        enter = expandVertically() + fadeIn(),
                        exit = shrinkVertically() + fadeOut()
                    ) {
                        Row(
                            Modifier.padding(top = 8.dp)
                                .widthIn(max = 720.dp)
                                .horizontalScroll(rememberScrollState())
                                .glass(RoundedCornerShape(20.dp), strong = true)
                                .padding(6.dp),
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            val v = view
                            KeyChip("Esc") { v?.tap(Keys.ESC) }
                            KeyChip("Tab") { v?.tap(Keys.TAB) }

                            for ((label, sc) in listOf(
                                "Win" to Keys.WIN,
                                "Ctrl" to Keys.CTRL,
                                "Alt" to Keys.ALT,
                                "Shift" to Keys.SHIFT
                            )) {
                                KeyChip(label, active = sc in sticky) {
                                    v?.toggleSticky(sc)
                                }
                            }

                            KeyChip("Del") { v?.tap(Keys.DELETE) }
                            KeyChip("←") { v?.tap(Keys.LEFT) }
                            KeyChip("↑") { v?.tap(Keys.UP) }
                            KeyChip("↓") { v?.tap(Keys.DOWN) }
                            KeyChip("→") { v?.tap(Keys.RIGHT) }
                            KeyChip("Enter") { v?.tap(Keys.ENTER) }
                            KeyChip("Ctrl+Alt+Del") {
                                v?.chord(Keys.CTRL, Keys.ALT, Keys.DELETE)
                            }
                        }
                    }

                    AnimatedVisibility(
                        powerMenu,
                        enter = scaleIn(initialScale = 0.9f) + fadeIn(),
                        exit = fadeOut()
                    ) {
                        Row(
                            Modifier.padding(top = 8.dp),
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            GhostButton("Shut down", icon = Glyphs.Power) {
                                powerMenu = false
                                VmService.shutdown(ctx)
                            }
                            GhostButton(
                                "Force stop",
                                icon = Glyphs.Close,
                                color = Pane.Danger
                            ) {
                                powerMenu = false
                                VmService.kill(ctx)
                            }
                        }
                    }
                }
            }

            if (!bar) {
                Box(
                    Modifier.padding(top = 2.dp)
                        .pressable { bar = true }
                        .glass(RoundedCornerShape(50))
                        .width(72.dp)
                        .height(22.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    Box(
                        Modifier.width(32.dp)
                            .height(4.dp)
                            .background(Pane.Dim, RoundedCornerShape(2.dp))
                    )
                }
            }
        }

        if (!installed && vm is VmState.Running) {
            val since = (vm as VmState.Running).since
            val minutes by produceState(0L, since) {
                while (true) {
                    value = (System.currentTimeMillis() - since) / 60_000
                    delay(15_000)
                }
            }

            Column(
                Modifier.align(Alignment.BottomCenter)
                    .fillMaxWidth()
                    .widthIn(max = 640.dp)
                    .safeDrawingPadding()
                    .padding(12.dp)
                    .glass(RoundedCornerShape(22.dp), strong = true)
                    .padding(12.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text(
                    "Installing Windows · $minutes min",
                    color = Pane.Ink,
                    fontSize = 14.sp,
                    modifier = Modifier.fillMaxWidth()
                )

                Spacer(Modifier.height(8.dp))

                GhostButton(
                    "At Shell>? Start installer",
                    modifier = Modifier.fillMaxWidth(),
                    icon = Glyphs.Disc
                ) {
                    // The Windows ISO is mapped as FS1 on this USB layout; FS0 is the setup disc.
                    view?.type("fs1:\\efi\\boot\\bootaa64.efi\n")
                }

                Spacer(Modifier.height(6.dp))

                GhostButton(
                    "I see the desktop",
                    modifier = Modifier.fillMaxWidth(),
                    icon = Glyphs.Check
                ) {
                    confirmInstalled = true
                }
            }
        }
    }
    if (confirmInstalled) {
        AlertDialog(
            onDismissRequest = { confirmInstalled = false },
            title = { Text("Windows desktop is ready?") },
            text = {
                Text("Confirm only if you can see and use the Windows desktop. Pane will then disconnect the installer media for future boots.")
            },
            confirmButton = {
                TextButton(onClick = {
                    WindowsVm.markInstalled(ctx)
                    installed = true
                    confirmInstalled = false
                }) { Text("Yes, desktop is ready") }
            },
            dismissButton = {
                TextButton(onClick = { confirmInstalled = false }) { Text("Not yet") }
            }
        )
    }
}

@Composable
private fun KeyChip(label: String, active: Boolean = false, onClick: () -> Unit) {
    Box(
        Modifier.pressable(onClick = onClick)
            .glass(RoundedCornerShape(14.dp), strong = active)
            .background(
                if (active) Pane.Accent.copy(alpha = 0.25f)
                else Color.Transparent
            )
            .padding(horizontal = 14.dp, vertical = 10.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            label,
            color = if (active) Pane.Accent else Pane.Ink,
            fontSize = 14.sp,
            fontWeight = FontWeight.Medium
        )
    }
}

@Composable
private fun FailurePanel(log: String, onHome: () -> Unit) {
    Column(
        Modifier.widthIn(max = 640.dp)
            .glass(RoundedCornerShape(28.dp), strong = true)
            .padding(24.dp)
    ) {
        Text(
            "Windows stopped",
            color = Pane.Ink,
            fontSize = 22.sp,
            fontWeight = FontWeight.SemiBold
        )
        Spacer(Modifier.height(10.dp))
        Text(
            log,
            color = Pane.Dim,
            fontSize = 12.sp,
            fontFamily = FontFamily.Monospace,
            lineHeight = 17.sp,
            modifier = Modifier.height(220.dp).verticalScroll(rememberScrollState()),
        )
        Spacer(Modifier.height(18.dp))
        PrimaryButton("Back to Pane", icon = Glyphs.Back) {
            VmService.state.value = VmState.Stopped
            onHome()
        }
    }
}

@Composable
private fun FullScreen() {
    val activity = LocalContext.current as Activity
    DisposableEffect(Unit) {
        val w = activity.window
        val c = WindowCompat.getInsetsController(w, w.decorView)
        c.systemBarsBehavior =
            WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        c.hide(WindowInsetsCompat.Type.systemBars())
        w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

        onDispose {
            c.show(WindowInsetsCompat.Type.systemBars())
            w.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }
}
