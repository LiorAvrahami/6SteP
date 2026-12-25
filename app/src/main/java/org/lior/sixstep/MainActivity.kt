package org.lior.sixstep

import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.os.Bundle
import android.os.SystemClock
import android.util.AttributeSet
import android.view.View
import android.view.ViewGroup
import android.widget.ImageButton
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.widget.TooltipCompat
import kotlin.math.hypot
import kotlin.math.roundToInt

/** The launcher (the user's layout draft, 2026-10-28): the daily exercise with how long it takes, explore, and in the
 *  left column the course button with the title beside it, a little floor dancing the "quick recap" at 1.5 times the
 *  exercise's tempo, and the heart, settings, help and share buttons. Help puts two explanations with arrows to their
 *  buttons where the little floor is.
 *
 *  Everything on it is of one course (user 2026-12-25: "it's best to have separation between the courses"): the button in
 *  the top left corner opens the list of them, the title has the course's colour and its name. */
class MainActivity : AppCompatActivity() {
    companion object { const val SNIPPET_SPEED = 1.5 }

    private lateinit var snippet: FloorView
    private lateinit var helpPanel: View
    private lateinit var arrows: HelpArrows
    private lateinit var time: TextView
    private lateinit var recapLabel: View
    private lateinit var courses: Courses
    private lateinit var course: Course
    private var dailyName: String? = null
    private var dailyBeats = 0.0
    private var tl: Timeline? = null              // the quick recap
    private var bpm = 120.0
    private var t0 = 0L
    private var running = false
    private var helpOn = false

    private val tick = object : Runnable {
        override fun run() {
            if (!running) return
            val t = tl
            if (t != null && t.length > 0) {
                val span = t.length + Piece.LEAD_IN
                val b = ((SystemClock.uptimeMillis() - t0) / 60000.0 * bpm * SNIPPET_SPEED) % span - Piece.LEAD_IN
                snippet.scene = Scene(t.feetAt(b), mapOf('L' to t.weights('L', b), 'F' to t.weights('F', b)), acts = t.actsAt(b))
            }
            snippet.postOnAnimation(this)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        Ui.bars(this, Ui.LAUNCHER_BG)
        findViewById<View>(R.id.root).setBackgroundColor(Ui.LAUNCHER_BG)
        findViewById<View>(R.id.snippetBox).background = Ui.box(this, Color.WHITE, ripple = false)
        val daily = findViewById<View>(R.id.daily); daily.background = Ui.box(this, Ui.DAILY)
        val explore = findViewById<View>(R.id.explore); explore.background = Ui.box(this, Ui.EXPLORE)
        val heart = findViewById<ImageButton>(R.id.heart); heart.background = Ui.box(this, Ui.HEART)
        val gear = findViewById<ImageButton>(R.id.gear); gear.background = Ui.box(this, Ui.GEAR)
        val help = findViewById<ImageButton>(R.id.help); help.background = Ui.box(this, Ui.HELP)
        val share = findViewById<ImageButton>(R.id.share); share.background = Ui.box(this, Color.WHITE)
        val helpDaily = findViewById<View>(R.id.helpDaily); helpDaily.setBackgroundColor(Ui.DAILY)
        val helpExplore = findViewById<View>(R.id.helpExplore); helpExplore.setBackgroundColor(Ui.EXPLORE)
        for (b in listOf(heart, gear, help, share)) TooltipCompat.setTooltipText(b, b.contentDescription)
        snippet = findViewById(R.id.snippet); snippet.showLabels = false; recapLabel = findViewById(R.id.recapLabel)
        helpPanel = findViewById(R.id.helpPanel); arrows = findViewById(R.id.arrows); time = findViewById(R.id.dailyTime)
        arrows.pairs = listOf(Pair(helpDaily, findViewById<View>(R.id.dailyIcon)), Pair(helpExplore, findViewById<View>(R.id.exploreIcon)))

        daily.setOnClickListener {
            val n = dailyName ?: return@setOnClickListener
            startActivity(Intent(this, DanceFloorActivity::class.java).putExtra("course", course.id)
                .putExtra("kind", Piece.COMPOSITION).putExtra("name", n).putExtra("autoplay", true))
        }
        explore.setOnClickListener { startActivity(Intent(this, ExploreActivity::class.java)) }
        heart.setOnClickListener { startActivity(Intent(this, HeartActivity::class.java)) }
        gear.setOnClickListener { startActivity(Intent(this, SettingsActivity::class.java)) }
        help.setOnClickListener { setHelp(!helpOn) }
        share.setOnClickListener { startActivity(Intent(this, ShareActivity::class.java)) }

        // the button opens the list, and so does the title: beside it, with the same outline, it looks like something to press
        courses = Courses.load(this)
        for (id in intArrayOf(R.id.course, R.id.logo)) findViewById<View>(id).setOnClickListener { chooseCourse() }
        // on a very narrow screen the cap and the arrow shrink with their button, so that they stay clear of its edge
        val button = findViewById<ViewGroup>(R.id.course)
        button.post {
            val k = button.width / Ui.dp(this, 64f)
            if (k > 0f && k < 1f) for (i in 0 until button.childCount) button.getChildAt(i).let { v ->
                v.layoutParams = v.layoutParams.also { p -> p.width = (p.width * k).toInt(); p.height = (p.height * k).toInt() }
            }
        }
        show(courses.chosen(this))
    }

    private fun chooseCourse() {
        Ui.list(this, findViewById(R.id.course), 256f, courses.all.map { it.name }, courses.all.indexOf(course), Color.parseColor(course.color), 16f, atEnd = false) { i ->
            val c = courses.all[i]
            if (c !== course) {
                getSharedPreferences("6step", MODE_PRIVATE).edit().putString(Courses.PREF, c.id).apply()
                show(c); showTime(); t0 = SystemClock.uptimeMillis()
            }
        }
    }

    /** the launcher of this course: its colour and name, its daily exercise, its quick recap on the little floor */
    private fun show(c: Course) {
        course = c
        val color = Color.parseColor(c.color)
        val button = findViewById<View>(R.id.course)
        button.background = Ui.box(this, color); findViewById<View>(R.id.logo).background = Ui.box(this, color)
        button.contentDescription = getString(R.string.choose_course) + ": " + c.name
        TooltipCompat.setTooltipText(button, getString(R.string.choose_course))
        findViewById<TextView>(R.id.courseName).text = c.name
        // composed once: the compositions are not edited on the phone any more
        val store = CompositionStore(this, c)
        val d = store.daily()
        dailyName = d?.name; dailyBeats = 0.0; tl = null
        if (d != null) {
            val data = DanceData.load(this, c)
            val whole = Composer.compose(data, store.sequence(d), d.startState, Piece.SWING)
            if (whole.errors.isEmpty()) dailyBeats = whole.length
            // the quick recap (shipped in compositions.json): every element once, in the order the user learned them
            store.find(CompositionStore.QUICK_RECAP)?.let { r ->
                val recap = Composer.compose(data, store.sequence(r), r.startState, Piece.SWING)
                if (recap.errors.isEmpty()) tl = Timeline(recap, Piece.SWING)
            }
        }
    }

    override fun onResume() {
        super.onResume()
        // the dance floor may have changed the song or the tempo
        bpm = tempo()
        showTime()
        if (!helpOn) startSnippet()
    }

    private fun showTime() {
        time.text = if (dailyBeats <= 0) "" else ((dailyBeats + 4) * 60.0 / bpm).roundToInt().let { s -> getString(R.string.minutes, s / 60, s % 60) }
    }

    override fun onPause() { super.onPause(); running = false }

    private fun startSnippet() {
        if (running) return
        running = true; t0 = SystemClock.uptimeMillis()
        snippet.postOnAnimation(tick)
    }

    private fun setHelp(on: Boolean) {
        helpOn = on
        helpPanel.visibility = if (on) View.VISIBLE else View.GONE
        snippet.visibility = if (on) View.INVISIBLE else View.VISIBLE
        recapLabel.visibility = snippet.visibility
        arrows.visibility = if (on) View.VISIBLE else View.GONE
        if (on) { running = false; arrows.post { arrows.invalidate() } } else startSnippet()
    }

    /** the tempo the daily exercise is danced at, at the chosen offset: the chosen song's; the first song's when all are
     *  played in their order; the songs' average when they are shuffled */
    private fun tempo(): Double {
        val prefs = getSharedPreferences("6step", MODE_PRIVATE)
        return MusicPlan.startTempo(Track.loadAll(this), Playback.storedSong(prefs), prefs.getInt("bpm_offset", 0))
    }
}

/** The help view's arrows: from each explanation to the icon of the button it explains (dark blue, as in the draft). */
class HelpArrows @JvmOverloads constructor(context: Context, attrs: AttributeSet? = null) : View(context, attrs) {
    var pairs: List<Pair<View, View>> = emptyList()
    private val d = resources.displayMetrics.density
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Ui.ARROW; style = Paint.Style.FILL }
    private val path = Path()
    private val me = IntArray(2)
    private val a = IntArray(2)
    private val b = IntArray(2)

    override fun onDraw(c: Canvas) {
        getLocationInWindow(me)
        for ((from, to) in pairs) {
            from.getLocationInWindow(a); to.getLocationInWindow(b)
            val x0 = a[0] - me[0] + from.width - 18 * d; val y0 = a[1] - me[1] + from.height * 0.5f
            val x1 = b[0] - me[0] - 8 * d; val y1 = b[1] - me[1] + to.height * 0.5f
            arrow(c, x0, y0, x1, y1)
        }
    }

    private fun arrow(c: Canvas, x0: Float, y0: Float, x1: Float, y1: Float) {
        val len = hypot(x1 - x0, y1 - y0); if (len < 1f) return
        val ux = (x1 - x0) / len; val uy = (y1 - y0) / len
        val head = 30 * d; val half = 17 * d; val shaft = 4.5f * d
        val bx = x1 - ux * head; val by = y1 - uy * head   // the middle of the head's base
        path.reset()
        path.moveTo(x0 - uy * shaft, y0 + ux * shaft); path.lineTo(bx - uy * shaft, by + ux * shaft)
        path.lineTo(bx - uy * half, by + ux * half); path.lineTo(x1, y1); path.lineTo(bx + uy * half, by - ux * half)
        path.lineTo(bx + uy * shaft, by - ux * shaft); path.lineTo(x0 + uy * shaft, y0 - ux * shaft)
        path.close()
        c.drawPath(path, paint)
    }
}
