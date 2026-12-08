import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.util.Locale;

public class Greenhouse {

    static String state = "IDLE";
    static int pumpStart = 0;
    static int restStart = 0;

    static void step(int raw, int time) {
        int soil = raw * 100 / 1023;

        if (raw < 10 || raw > 1013) {
            state = "FAULT";
        } else if (state.equals("FAULT")) {
            state = "IDLE";
        } else if (state.equals("IDLE")) {
            if (soil < 30) {
                state = "WATERING";
                pumpStart = time;
            }
        } else if (state.equals("WATERING")) {
            if (soil >= 60) {
                state = "IDLE";
            } else if (time - pumpStart >= 10) {
                state = "REST";
                restStart = time;
            }
        } else if (state.equals("REST")) {
            if (time - restStart >= 30) {
                state = "IDLE";
            }
        }
    }

    public static void main(String[] args) throws IOException {
        double soil = 45;
        double temp = 24;
        double humidity = 50;

        new File("data").mkdirs();
        FileWriter csv = new FileWriter("data/java_sim_log.csv");
        csv.write("time_s,temp_c,humidity_pct,soil_raw,soil_pct,pump,state\n");

        for (int time = 0; time <= 180; time++) {
            int raw;
            if (time >= 160 && time <= 165) {
                raw = 0;
            } else {
                raw = (int) Math.round(soil * 1023 / 100);
            }

            step(raw, time);

            boolean pump = state.equals("WATERING");

            String line = String.format(Locale.US, "%d,%.1f,%.1f,%d,%d,%d,%s",
                    time, temp, humidity, raw, raw * 100 / 1023, pump ? 1 : 0, state);
            csv.write(line + "\n");
            System.out.println(line);

            soil = soil - 0.5;
            boolean tankEmpty = time >= 95 && time < 130;
            if (pump && !tankEmpty) {
                soil = soil + 5;
            }
            if (soil < 5) {
                soil = 5;
            }
            if (soil > 100) {
                soil = 100;
            }

            temp = 24 + 3 * Math.sin(time / 25.0);
            if (pump) {
                humidity = 45.3 + 5 * Math.cos(time / 30.0);
            } else {
                humidity = 44.95 + 5 * Math.cos(time / 30.0);
            }
        }

        csv.close();
        System.out.println("Saved: data/java_sim_log.csv");
    }
}
