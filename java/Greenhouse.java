import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.util.Locale;

/**
 * Bonus: the same pseudocode as the Arduino sketch, written in Java.
 *
 * GreenhouseController = the logic (state machine, identical to sketch.ino).
 * main()               = a 180-second simulation of a greenhouse:
 *   - the soil dries by 0.5 %/s, the pump adds water while it is ON;
 *   - t = 95..130 s the water tank is empty (pump runs but soil does not get wetter) -> REST;
 *   - t = 160..165 s the soil sensor is broken (raw = 0) -> FAULT.
 * Results are printed and saved to data/java_sim_log.csv (same columns as the Arduino log).
 *
 * Compile & run (from the project root):
 *   javac -d java/out java/Greenhouse.java
 *   java  -cp java/out Greenhouse
 */
public class Greenhouse {

    enum State { IDLE, WATERING, REST, FAULT }

    static class GreenhouseController {
        static final int DRY_LIMIT = 30;
        static final int WET_LIMIT = 60;
        static final int FAULT_LOW = 10;
        static final int FAULT_HIGH = 1013;
        static final long MAX_PUMP_MS = 10_000;
        static final long REST_MS = 30_000;

        private State state = State.IDLE;
        private long pumpStart = 0;
        private long restStart = 0;

        /** One control step. raw = soil sensor ADC value 0..1023, now = time in ms. */
        State step(int raw, long now) {
            int soil = toPercent(raw);
            boolean sensorFault = raw < FAULT_LOW || raw > FAULT_HIGH;

            if (sensorFault) {
                state = State.FAULT;
                return state;
            }
            switch (state) {
                case FAULT:
                    state = State.IDLE;
                    break;
                case IDLE:
                    if (soil < DRY_LIMIT) {
                        state = State.WATERING;
                        pumpStart = now;
                    }
                    break;
                case WATERING:
                    if (soil >= WET_LIMIT) {
                        state = State.IDLE;
                    } else if (now - pumpStart >= MAX_PUMP_MS) {
                        state = State.REST;
                        restStart = now;
                    }
                    break;
                case REST:
                    if (now - restStart >= REST_MS) state = State.IDLE;
                    break;
            }
            return state;
        }

        boolean isPumpOn() { return state == State.WATERING; }

        boolean isAlarmOn() { return state == State.REST || state == State.FAULT; }

        /** Same as Arduino map(raw, 0, 1023, 0, 100). */
        static int toPercent(int raw) { return raw * 100 / 1023; }

        static int toRaw(double percent) { return (int) Math.round(percent * 1023 / 100.0); }
    }

    public static void main(String[] args) throws IOException {
        GreenhouseController ctrl = new GreenhouseController();
        double soil = 45.0;          // real soil moisture, %
        double temp = 24.0;
        double humidity = 50.0;

        new java.io.File("data").mkdirs();
        try (PrintWriter csv = new PrintWriter(new FileWriter("data/java_sim_log.csv"))) {
            String header = "time_s,temp_c,humidity_pct,soil_raw,soil_pct,pump,state";
            csv.println(header);
            System.out.println(header);

            for (int t = 0; t <= 180; t++) {
                boolean tankEmpty = t >= 95 && t < 130;
                boolean sensorBroken = t >= 160 && t <= 165;

                int raw = sensorBroken ? 0 : GreenhouseController.toRaw(soil);
                State s = ctrl.step(raw, t * 1000L);
                boolean pump = ctrl.isPumpOn();

                String line = String.format(Locale.US, "%d,%.1f,%.1f,%d,%d,%d,%s",
                        t, temp, humidity, raw, GreenhouseController.toPercent(raw), pump ? 1 : 0, s);
                csv.println(line);
                System.out.println(line + (ctrl.isAlarmOn() ? "   <-- ALARM" : ""));

                // physics of the simulated greenhouse
                soil -= 0.5;                               // evaporation
                if (pump && !tankEmpty) soil += 5.0;       // watering
                soil = Math.max(5, Math.min(100, soil));      // real soil never reads 0 %
                temp = 24.0 + 3.0 * Math.sin(t / 25.0);
                humidity = 45.0 + (pump ? 0.3 : -0.05) + 5.0 * Math.cos(t / 30.0);
            }
        }
        System.out.println("Saved: data/java_sim_log.csv");
    }
}
