package org.lior.sixstep

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.text.Layout
import android.text.SpannableString
import android.text.Spanned
import android.text.TextUtils
import android.text.style.RelativeSizeSpan
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.content.res.AppCompatResources
import androidx.core.content.res.ResourcesCompat
import androidx.core.graphics.drawable.DrawableCompat

/** Explore (the user's layout draft, 2026-10-28): the chosen course's dances (whose name stands at the top right, since
 *  2026-12-25) in three groups that fold; what is in them is the shared ExploreModel's. Each row: the name, its versions
 *  (the starting conditions of an element) as pills under it when they all fit, otherwise a raised button at the right of
 *  the name with a count badge that opens a list (the user's choice of the two picker options, 2026-10-29); a piece with
 *  one version shows where it starts and ends as plain text. Then three pictures of consecutive steps, centred on the
 *  step that stands out most (Rarity); drag a row sideways to move through its steps, which puts the others back where
 *  they began. A tap opens the dance floor on the first step of the version shown; the version chosen is remembered. */
class ExploreActivity : AppCompatActivity() {
    private class Row(val strip: StepStrip, var centre: Int)
    private val rows = ArrayList<Row>()
    private lateinit var course: Course
    private lateinit var model: ExploreModel
    private val d by lazy { resources.displayMetrics.density }
    private fun dp(v: Float): Int = (v * d).toInt()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_explore)
        Ui.bars(this, Ui.PAGE_BG)
        findViewById<View>(R.id.root).setBackgroundColor(Ui.PAGE_BG)
        val list = findViewById<LinearLayout>(R.id.list)
        course = Courses.load(this).chosen(this)
        model = ExploreModel(DanceData.load(this, course), CompositionStore(this, course), course)
        group(list, R.string.elements, "elements", true, model.elements)
        group(list, R.string.compositions, "compositions", true, model.compositions)
        group(list, R.string.building_blocks, "blocks", false, model.blocks)
    }

    /** a heading with its triangle (pointing at the heading when folded, down when open) and its rows */
    private fun group(list: LinearLayout, title: Int, key: String, openByDefault: Boolean, items: List<ExploreModel.Row>) {
        val first = list.childCount == 0
        if (items.isEmpty() && !first) return   // a course without building blocks has no heading for them
        val prefs = getSharedPreferences("6step", MODE_PRIVATE)
        val header = layoutInflater.inflate(R.layout.explore_header, list, false)
        header.findViewById<TextView>(R.id.headerTitle).setText(title)
        val triangle = header.findViewById<ImageView>(R.id.headerTriangle)
        val box = LinearLayout(this)
        box.orientation = LinearLayout.VERTICAL
        for (item in items) box.addView(rowView(box, item))
        var open = prefs.getBoolean("explore_open_$key", openByDefault)
        fun refresh() { box.visibility = if (open) View.VISIBLE else View.GONE; triangle.rotation = if (open) 0f else 90f }
        refresh()
        header.setOnClickListener { open = !open; prefs.edit().putBoolean("explore_open_$key", open).apply(); refresh() }
        if (first) {
            // whose dances these are, at the end of the first heading's line
            val line = LinearLayout(this)
            line.gravity = Gravity.CENTER_VERTICAL
            line.addView(header)
            line.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
            val which = TextView(this)
            which.text = course.name; which.textSize = 14f; which.setTextColor(Color.BLACK); which.typeface = ResourcesCompat.getFont(this, R.font.inter_extrabold)
            which.setPadding(dp(10f), dp(5f), dp(10f), dp(5f))
            which.background = Ui.box(this, Color.parseColor(course.color), 1.5f, ripple = false)
            line.addView(which)
            list.addView(line)
        } else list.addView(header)
        list.addView(box)
    }

    private fun rowView(parent: ViewGroup, item: ExploreModel.Row): View {
        val versions = item.versions
        val prefs = getSharedPreferences("6step", MODE_PRIVATE)
        val v = layoutInflater.inflate(R.layout.explore_row, parent, false)
        val nameBox = v.findViewById<View>(R.id.rowName)
        nameBox.background = Ui.box(this, Ui.ROW, 1f, 0f, Ui.ROW_EDGE, radiiDp = floatArrayOf(10f, 0f, 0f, 10f))
        val title = v.findViewById<TextView>(R.id.rowTitle)
        title.text = item.title
        fun twoLines() { title.isSingleLine = false; title.maxLines = 2 }
        if (versions.size == 1) twoLines()   // no pills under it: room for a long name
        val column = v.findViewById<View>(R.id.rowColumn)
        val facing = v.findViewById<TextView>(R.id.rowFacing)
        val pills = v.findViewById<LinearLayout>(R.id.rowPills)
        val chip = v.findViewById<View>(R.id.rowChip)
        val chipBox = v.findViewById<View>(R.id.rowChipBox)
        val chipText = v.findViewById<TextView>(R.id.rowChipText)
        val strip = v.findViewById<StepStrip>(R.id.rowStrip)
        strip.cellsAcross = 3f; strip.separators = true
        val row = Row(strip, 0)
        rows.add(row)
        var chosen = prefs.getInt(item.key, 0).coerceIn(0, versions.size - 1)
        val pillViews = ArrayList<TextView>()
        var room = Float.MAX_VALUE   // px for the version button's two lines, each cut at the end where it is longer (the list has them whole)
        fun chipLine(s: String): CharSequence = TextUtils.ellipsize(s, chipText.paint, room, TextUtils.TruncateAt.END)

        fun show(i: Int) {
            chosen = i
            val ver = versions[i]
            chipText.text = TextUtils.concat(chipLine(ver.facing), "\n", chipLine(ver.foot))
            for ((k, p) in pillViews.withIndex()) stylePill(p, k == i)
            strip.cells = ver.cells
            row.centre = model.centre(ver)
            strip.scrollToCell(row.centre, false)
        }
        fun pick(i: Int) { prefs.edit().putInt(item.key, i).apply(); show(i) }

        if (versions.size == 1) {
            facing.text = versions[0].line
            facing.visibility = View.VISIBLE; pills.visibility = View.GONE
        } else {
            for ((i, ver) in versions.withIndex()) {
                val label = SpannableString(ver.facing + "\n" + ver.footShort)
                label.setSpan(RelativeSizeSpan(0.875f), ver.facing.length + 1, label.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
                val p = TextView(this)
                p.text = label; p.textSize = 12f; p.typeface = ResourcesCompat.getFont(this, R.font.inter_extrabold)
                p.gravity = Gravity.CENTER_VERTICAL; p.minHeight = dp(44f); p.setPadding(dp(11f), 0, dp(12f), 0)
                p.setLineSpacing(0f, 0.95f); p.compoundDrawablePadding = dp(5f); p.isClickable = true
                p.maxLines = 2   // also while the pills are measured in a row too narrow for them, so that it is never higher than it ends up
                p.setOnClickListener { pick(i) }
                val lp = LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT)
                if (i > 0) lp.marginStart = dp(6f)
                pills.addView(p, lp); pillViews.add(p)
            }
            chipBox.background = Ui.raised(this, Ui.VERSION)
            chipBox.contentDescription = getString(R.string.choose_version)
            v.findViewById<TextView>(R.id.rowChipCount).let { c -> c.text = versions.size.toString(); c.background = Ui.box(this, Color.BLACK, 0f, 11f, ripple = false) }
            // the list under the button: the version shown tinted and bold, a tap on another chooses it
            chipBox.setOnClickListener { Ui.list(this, chipBox, 300f, versions.map { it.line }, chosen, Ui.VERSION, 14f, atEnd = true) { pick(it) } }
            // the pills when they all fit beside the strip, else the button (decided once the row has its width)
            column.addOnLayoutChangeListener(object : View.OnLayoutChangeListener {
                override fun onLayoutChange(view: View, left: Int, top: Int, right: Int, bottom: Int, oldLeft: Int, oldTop: Int, oldRight: Int, oldBottom: Int) {
                    if (right - left <= 0) return
                    view.removeOnLayoutChangeListener(this)
                    pills.measure(View.MeasureSpec.UNSPECIFIED, View.MeasureSpec.UNSPECIFIED)
                    val fits = pills.measuredWidth <= right - left
                    view.post {
                        if (fits) pills.visibility = View.VISIBLE
                        else {
                            // nothing stands under the name then: it may take two lines, and has the room for them before the
                            // button's text has any more than it needs (up to half of the box on a narrow phone)
                            pills.visibility = View.GONE; chip.visibility = View.VISIBLE; twoLines()
                            val inside = nameBox.width - nameBox.paddingStart - nameBox.paddingEnd
                            val besideText = dp(12f + 14f + 10f + 18f + 15f + 10f)   // the button's margins, paddings and arrow (explore_row.xml)
                            room = (inside - minOf(twoLineWidth(title), inside / 2f) - besideText).coerceAtLeast(0f)
                            show(chosen)
                        }
                    }
                }
            })
        }
        show(chosen)
        strip.onDragStart = { for (r in rows) if (r !== row) r.strip.scrollToCell(r.centre, false) }   // at once, not gliding (user 2026-10-29)
        strip.onTap = { open(versions[chosen].piece) }
        nameBox.setOnClickListener { open(versions[chosen].piece) }
        return v
    }

    /** the least width in which a name goes on two lines, broken at a space */
    private fun twoLineWidth(t: TextView): Float {
        val s = t.text; var best = Layout.getDesiredWidth(s, t.paint)
        for (i in s.indices) if (s[i] == ' ') best = minOf(best, maxOf(Layout.getDesiredWidth(s, 0, i, t.paint), Layout.getDesiredWidth(s, i + 1, s.length, t.paint)))
        return best + 1f
    }

    /** a version pill: black with a tick when it is the one shown, outlined otherwise */
    private fun stylePill(p: TextView, selected: Boolean) {
        p.background = Ui.box(this, if (selected) Color.BLACK else Color.TRANSPARENT, 1.5f, 22f)
        p.setTextColor(if (selected) Color.WHITE else Color.BLACK)
        val tick = if (!selected) null else AppCompatResources.getDrawable(this, R.drawable.ic_check)?.mutate()?.also {
            DrawableCompat.setTint(it, Color.WHITE); it.setBounds(0, 0, dp(14f), dp(14f))
        }
        p.setCompoundDrawablesRelative(tick, null, null, null)
    }

    /** the dance floor, always on the first step: the start position (user 2026-10-28) */
    private fun open(p: Piece) {
        startActivity(Intent(this, DanceFloorActivity::class.java).putExtra("course", course.id).putExtra("kind", p.kind).putExtra("name", p.name).putExtra("variant", p.variant))
    }
}
