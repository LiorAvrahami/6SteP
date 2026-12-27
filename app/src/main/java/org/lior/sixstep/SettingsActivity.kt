package org.lior.sixstep

import android.content.Context
import android.graphics.Color
import android.os.Bundle
import android.view.View
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.materialswitch.MaterialSwitch

/** Settings (the draft leaves the page empty): what used to be switches on the old main screen and chips in the old
 *  player's bar. The dance floor's mute button silences everything at once; these choose what is heard when it does not.
 *  Above them, one choice that is not about sound: how many beats the dancers step in place before the part that a swipe
 *  went to while a composition plays, 0, 2 or 4 (user 2026-12-27: "make this a setting"). */
class SettingsActivity : AppCompatActivity() {
    companion object {
        /** that choice, for the dance floor */
        fun leadBeats(ctx: Context): Int = ctx.getSharedPreferences("6step", Context.MODE_PRIVATE).let { DanceFloor.leadBeats(it.getInt(DanceFloor.LEAD_KEY, -1), it.getBoolean("lead_in", true)) }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_settings)
        Ui.bars(this, Ui.LAUNCHER_BG)
        findViewById<View>(R.id.root).setBackgroundColor(Ui.LAUNCHER_BG)
        val prefs = getSharedPreferences("6step", MODE_PRIVATE)
        fun bind(id: Int, key: String, fallback: Boolean) {
            val s = findViewById<MaterialSwitch>(id)
            s.background = Ui.box(this, Color.WHITE, ripple = false)
            s.isChecked = prefs.getBoolean(key, fallback)
            s.setOnCheckedChangeListener { _, on -> prefs.edit().putBoolean(key, on).apply() }
        }
        findViewById<View>(R.id.setLeadIn).background = Ui.box(this, Color.WHITE, ripple = false)
        val ways = listOf(R.id.lead0, R.id.lead2, R.id.lead4).map { findViewById<TextView>(it) }.zip(DanceFloor.LEADS)
        fun show(chosen: Int) { for ((w, n) in ways) {
            w.text = n.toString(); w.isSelected = n == chosen
            w.background = if (n == chosen) Ui.box(this, getColor(R.color.leader), 0f, 20f) else Ui.box(this, Color.rgb(0xE6, 0xE0, 0xE9), 2f, 20f, Color.rgb(0x79, 0x74, 0x7E))
            w.setTextColor(if (n == chosen) Color.WHITE else Color.BLACK)
        } }
        for ((w, n) in ways) w.setOnClickListener { prefs.edit().putInt(DanceFloor.LEAD_KEY, n).apply(); show(n) }
        show(leadBeats(this))
        bind(R.id.setOverlay, "metronome_over_music", false)
        bind(R.id.setSnare, "snare_on", true)
        bind(R.id.setHihat, "hihat_on", true)
        bind(R.id.setVoice, "speak_annotations", true)
        // the dance floor's hints from the beginning: every flag down again (user 2026-11-21: "add a button in the
        // settings to reset the hints")
        findViewById<TextView>(R.id.hintsAgain).let { again ->
            again.background = Ui.box(this, Color.WHITE)
            again.setOnClickListener {
                val e = prefs.edit()
                for (h in Hint.values()) e.remove(h.flag)
                e.apply()
                Toast.makeText(this, R.string.hints_again_done, Toast.LENGTH_SHORT).show()
            }
        }
        val version = try { packageManager.getPackageInfo(packageName, 0).versionName ?: "" } catch (e: Exception) { "" }
        findViewById<TextView>(R.id.about).text = getString(R.string.about, version)
    }
}
