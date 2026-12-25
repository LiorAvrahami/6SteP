package org.lior.sixstep.web

import kotlinx.browser.document
import kotlinx.browser.window
import org.lior.sixstep.Course
import org.lior.sixstep.Piece
import org.lior.sixstep.Texts
import org.w3c.dom.HTMLElement

/** The page: it reads the dance data, then shows one screen at a time, chosen by the address's "#" part, so that the
 *  browser's own back button goes back a screen:
 *    (nothing)                            the launcher
 *    #explore   #settings   #heart
 *    #floor/<kind>/<name>/<variant>       the dance floor on a piece; "/play" after it starts it playing at once
 *  Explore and the floor show the dances of a course: of the user's first one, or of the one whose id comes before them
 *  (#charleston/explore), so that an address always leads to the same page (2026-12-25). */
object App {
    val assets = WebAssets()
    lateinit var player: WebPlayer
    private var current: Screen? = null
    private var depth = 0          // how many screens deep we are from where the page was opened
    private val host: HTMLElement get() = document.getElementById("app") as HTMLElement

    fun start() {
        Display.start()
        // the music starts coming the moment the tracks are known, before anything is shown (user 2026-11-21)
        assets.load({ player = WebPlayer(assets); player.preload() }) { failed ->
            if (failed != null) { host.textContent = ""; host.appendChild(el("div", "boot", "6SteP could not read $failed. Check the connection and reload the page.") { style.fontSize = "18px"; style.padding = "24px"; style.textAlign = "center" }); return@load }
            // the songs the listener added on an earlier visit are tracks again by now: the player learns of them
            if (assets.tracks.size != player.tracks.size) player.tracksChanged()
            window.addEventListener("hashchange", { route() })
            // the font first, so that the first drawing already has it; never longer than a moment
            var routed = false
            val go = { if (!routed) { routed = true; route() } }
            try { document.asDynamic().fonts.load("700 20px Inter").then({ _: dynamic -> document.asDynamic().fonts.load("800 13px Inter") }).then({ _: dynamic -> document.asDynamic().fonts.load("600 10px Inter") }).then({ _: dynamic -> go() }, { _: dynamic -> go() }) } catch (e: Throwable) { go() }
            window.setTimeout({ go() }, 1500)
            window.setTimeout({ assets.fetchOtherCourses() }, 2500)
        }
    }

    private fun enc(s: String): String = window.asDynamic().encodeURIComponent(s) as String
    private fun dec(s: String): String = try { window.asDynamic().decodeURIComponent(s) as String } catch (e: Throwable) { s }

    fun floorPath(kind: String, name: String, variant: Int, autoplay: Boolean): String =
        "floor/$kind/${enc(name)}/$variant" + (if (autoplay) "/play" else "")

    /** to another screen, of the course shown now */
    fun go(path: String) { depth++; window.location.hash = (if (assets.course.main || !ofCourse(path)) "" else assets.course.id + "/") + path }

    /** the pages that show a course's dances */
    private fun ofCourse(path: String): Boolean = path.substringBefore('/') in setOf("explore", "floor")

    // Which course was asked for last, in the menu or by an address: one whose dances are still coming then is given up.
    private var asked = 0
    /** the course chosen in the launcher's menu whose dances are still coming (a slow connection, in the first seconds);
     *  the launcher has its name already */
    var coming: Course? = null
        private set
    private var next: (() -> Unit)? = null   // what the listener tapped meanwhile

    /** the launcher's menu: another course, on the launcher */
    fun choose(c: Course) {
        val n = ++asked; coming = null; next = null
        if (window.location.hash.length > 1) window.history.replaceState(null, "", "#")   // the launcher's own address, whatever led to it
        if (c === assets.course) return
        coming = c
        window.setTimeout({ if (n == asked && coming != null) toast(Texts.loadingCourse(c.name)) }, 400)
        assets.use(c, { n == asked }) { failed ->
            val then = next; coming = null; next = null
            if (current is Launcher) show(listOf(""))   // in the course's colour, with its dances; or what it was before
            if (failed != null) toast(unread(failed)) else then?.invoke()
        }
    }

    /** does it with the dances of the course that the launcher shows: now, or as soon as they are here */
    fun withCourse(f: () -> Unit) { if (coming == null) f() else next = f }

    private fun unread(what: String) = "6SteP could not read $what. Check the connection and try again."

    /** back a screen; the launcher when the page was opened on this one */
    fun back() { if (depth > 0) { depth--; window.history.back() } else window.location.hash = "" }

    private fun route() {
        val path = window.location.hash.removePrefix("#").removePrefix("/")
        val named = assets.courses.all.firstOrNull { it.id == path.substringBefore('/') }
        val parts = (if (named != null) path.substringAfter('/', "") else path).split('/')
        val wanted = named ?: if (ofCourse(path)) assets.courses.main else null   // null: a page without a course's dances
        if (wanted == null && coming != null) { next = null; show(parts); return }   // the course chosen in the menu goes on coming
        val n = ++asked; coming = null; next = null
        if (wanted == null || wanted === assets.course) { show(parts); return }
        assets.use(wanted, { n == asked }) { failed ->
            // what cannot be read: the launcher, and its address in the place of the one that failed, so that no way back leads there
            if (failed != null) window.history.replaceState(null, "", "#")
            show(if (failed == null) parts else listOf(""))
            if (failed != null) toast(unread(failed))
        }
    }

    private fun show(parts: List<String>) {
        val next: Screen = when {
            parts[0] == "explore" -> Explore()
            parts[0] == "settings" -> Settings()
            parts[0] == "heart" -> Heart()
            parts[0] == "share" -> Share()
            parts[0] == "floor" && parts.size >= 4 -> FloorScreen(parts[1], dec(parts[2]), parts[3].toIntOrNull() ?: 0, parts.getOrNull(4) == "play")
            else -> Launcher()
        }
        current?.detach()
        host.textContent = ""   // the screen that was shown, and any window or message over it
        Display.want(next.sideways)
        host.appendChild(next.root)
        current = next
        window.scrollTo(0.0, 0.0)
        document.title = if (next is FloorScreen) "${dec(parts.getOrElse(2) { "" })} · ${Texts.APP_NAME}" else Texts.APP_NAME
        next.attach()
    }
}

fun main() {
    App.start()
}
