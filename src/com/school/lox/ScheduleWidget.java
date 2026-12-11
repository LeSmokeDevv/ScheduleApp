package com.school.lox;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.widget.RemoteViews;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.File;
import java.util.Calendar;
import java.util.Scanner;

public class ScheduleWidget extends AppWidgetProvider {
    static final String ACT = "com.school.lox.REFRESH";
    @Override public void onUpdate(Context c, AppWidgetManager m, int[] ids) { for (int id : ids) upd(c, m, id); alarm(c); }
    @Override public void onAppWidgetOptionsChanged(Context c, AppWidgetManager m, int id, Bundle o) { upd(c, m, id); }
    @Override public void onReceive(Context c, Intent i) {
        super.onReceive(c, i);
        if (ACT.equals(i.getAction())) {
            AppWidgetManager m = AppWidgetManager.getInstance(c);
            for (int id : m.getAppWidgetIds(new ComponentName(c, ScheduleWidget.class))) upd(c, m, id);
            alarm(c);
        }
    }
    static void alarm(Context c) {
        AlarmManager a = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        PendingIntent p = PendingIntent.getBroadcast(c, 0, new Intent(c, ScheduleWidget.class).setAction(ACT), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        a.set(AlarmManager.RTC, System.currentTimeMillis() + 60000, p);
    }
    static int tm(String s) { String[] p = s.split(":"); return Integer.parseInt(p[0]) * 60 + Integer.parseInt(p[1]); }
    static void upd(Context c, AppWidgetManager m, int id) {
        RemoteViews rv = new RemoteViews(c.getPackageName(), R.layout.widget);
        try {
            File f = new File(c.getFilesDir(), "app/widget.json");
            Scanner sc = new Scanner(f, "UTF-8").useDelimiter("\\A");
            JSONObject j = new JSONObject(sc.next());
            sc.close();
            float d = c.getResources().getDisplayMetrics().density * 0.6f;
            Bundle o = m.getAppWidgetOptions(id);
            int w = (int) (Math.max(o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH), 200) * d);
            int h = (int) (Math.max(o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT), 100) * d);
            Bitmap bm = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
            GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{Color.parseColor(j.getString("c1")), Color.parseColor(j.getString("c2"))});
            g.setCornerRadius(28 * d); g.setBounds(0, 0, w, h); g.draw(new Canvas(bm));
            rv.setImageViewBitmap(R.id.bg, bm);
            Calendar k = Calendar.getInstance(); int wd = (k.get(Calendar.DAY_OF_WEEK) + 5) % 7; int mi = k.get(Calendar.HOUR_OF_DAY) * 60 + k.get(Calendar.MINUTE);
            JSONArray ls = j.getJSONArray("days").getJSONArray(wd); JSONArray bl = j.getJSONArray("bells");
            int n = ls.length(); boolean show = j.getBoolean("show") && bl.length() > 0; String st; String nextSubj = ""; int cur = -1;
            if (n == 0) st = "Выходной — уроков нет";
            else if (!show) st = "Уроков сегодня: " + n;
            else {
                st = "Уроки закончились";
                for (int i = 0; i < Math.min(n, bl.length()); i++) {
                    int a = tm(bl.getJSONArray(i).getString(0)); int z = tm(bl.getJSONArray(i).getString(1));
                    if (mi < a) { st = i == 0 ? "До 1 урока " + (a - mi) + " мин" : "Перемена · до " + (i + 1) + " урока " + (a - mi) + " мин"; nextSubj = ls.getString(i); break; }
                    if (mi < z) { st = (i + 1) + " урок · до конца " + (z - mi) + " мин"; cur = i; break; }
                }
            }
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < n; i++) { if (i > 0) sb.append("\n"); sb.append(i == cur ? "● " : "").append(i + 1).append(". ").append(ls.getString(i)); if (show && i < bl.length()) sb.append("  ").append(bl.getJSONArray(i).getString(0)); }
            int tx = Color.parseColor(j.getString("tx"));
            rv.setTextViewText(R.id.day, j.getJSONArray("names").getString(wd)); rv.setTextColor(R.id.day, tx);
            String fullStatus = st; if (!nextSubj.isEmpty()) fullStatus += "\nСледующий: " + nextSubj;
            rv.setTextViewText(R.id.status, fullStatus); rv.setTextColor(R.id.status, Color.parseColor(j.getString("ac")));
            rv.setTextViewText(R.id.list, sb.toString()); rv.setTextColor(R.id.list, tx);
        } catch (Exception e) { rv.setTextViewText(R.id.day, "Расписание"); rv.setTextViewText(R.id.status, "Откройте приложение"); rv.setTextViewText(R.id.list, ""); }
        Intent li = c.getPackageManager().getLaunchIntentForPackage(c.getPackageName());
        if (li != null) rv.setOnClickPendingIntent(R.id.root, PendingIntent.getActivity(c, 0, li, PendingIntent.FLAG_IMMUTABLE));
        m.updateAppWidget(id, rv);
    }
}
