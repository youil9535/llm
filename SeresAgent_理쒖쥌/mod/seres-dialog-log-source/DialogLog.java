package online.seres.dialoglog;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.loader.api.FabricLoader;

import java.io.BufferedWriter;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.lang.reflect.RecordComponent;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Instant;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * NPC 대화창(마인크래프트 Dialog 화면)이 열리면 제목, 대사, 버튼 글자를
 * SeresAgent 기록 폴더(events)에 JSONL 한 줄로 저장한다.
 * 대화창만 읽는다. 채팅, 입력창, 서버 전송은 하지 않는다.
 */
public class DialogLog implements ClientModInitializer {
    private static final String SESSION = UUID.randomUUID().toString();
    private static Class<?> dialogScreenClass;   // net.minecraft.class_11473 (DialogScreen)
    private static Class<?> dialogClass;         // net.minecraft.class_11419 (Dialog)
    private static Class<?> textClass;           // net.minecraft.class_2561 (Text)
    private static Path eventFile;
    private static String lastKey = "";
    private static long lastTime = 0;

    @Override
    public void onInitializeClient() {
        try {
            dialogScreenClass = Class.forName("net.minecraft.class_11473");
            dialogClass = Class.forName("net.minecraft.class_11419");
            textClass = Class.forName("net.minecraft.class_2561");
        } catch (Throwable error) {
            System.out.println("[SeresDialogLog] 대화창 클래스를 못 찾아서 꺼짐: " + error);
            return;
        }
        ScreenEvents.AFTER_INIT.register((client, screen, width, height) -> {
            try {
                if (dialogScreenClass.isInstance(screen)) {
                    record(screen);
                }
            } catch (Throwable error) {
                System.out.println("[SeresDialogLog] 기록 실패(게임에는 영향 없음): " + error);
            }
        });
        System.out.println("[SeresDialogLog] 시작");
    }

    private static void record(Object screen) throws Exception {
        Object dialog = null;
        for (Class<?> c = screen.getClass(); c != null && dialog == null; c = c.getSuperclass()) {
            for (Field field : c.getDeclaredFields()) {
                if (dialogClass.isAssignableFrom(field.getType())) {
                    field.setAccessible(true);
                    dialog = field.get(screen);
                    break;
                }
            }
        }
        if (dialog == null) return;

        List<String> lines = new ArrayList<>();
        collect(dialog, lines, new IdentityHashMap<>(), 0);
        if (lines.isEmpty()) return;

        // 창 크기가 바뀌어 같은 화면이 다시 열린 경우는 한 번만 기록
        String key = String.join("\n", lines);
        long now = System.currentTimeMillis();
        if (key.equals(lastKey) && now - lastTime < 5000) return;
        lastKey = key;
        lastTime = now;

        StringBuilder json = new StringBuilder();
        json.append("{\"schema_version\": 1, \"id\": \"").append(UUID.randomUUID())
            .append("\", \"timestamp\": \"").append(Instant.now())
            .append("\", \"session_id\": \"").append(SESSION)
            .append("\", \"kind\": \"dialog_text\", \"payload\": {\"title\": \"").append(escape(lines.get(0)))
            .append("\", \"lines\": [");
        for (int i = 1; i < lines.size(); i++) {
            if (i > 1) json.append(", ");
            json.append('"').append(escape(lines.get(i))).append('"');
        }
        json.append("]}}");
        write(json.toString());
    }

    // 대화창 데이터(레코드)를 따라 내려가며 글자(Text)만 모은다
    private static void collect(Object value, List<String> out, Map<Object, Boolean> seen, int depth) throws Exception {
        if (value == null || depth > 8 || out.size() > 80) return;
        if (textClass.isInstance(value)) {
            Method getString = textClass.getMethod("getString");   // 공개 인터페이스 쪽 메서드로 호출
            String text = ((String) getString.invoke(value)).replaceAll("[\\ue000-\\uf8ff]", "").trim();
            if (!text.isEmpty() && !out.contains(text)) out.add(text);
            return;
        }
        if (seen.put(value, Boolean.TRUE) != null) return;
        if (value instanceof Optional<?> optional) {
            if (optional.isPresent()) collect(optional.get(), out, seen, depth + 1);
            return;
        }
        if (value instanceof Collection<?> list) {
            for (Object item : list) collect(item, out, seen, depth + 1);
            return;
        }
        if (value.getClass().isRecord()) {
            for (RecordComponent component : value.getClass().getRecordComponents()) {
                Method accessor = component.getAccessor();
                accessor.setAccessible(true);
                collect(accessor.invoke(value), out, seen, depth + 1);
            }
        }
    }

    private static synchronized void write(String line) throws Exception {
        if (eventFile == null) {
            Path folder = dataFolder().resolve("events");
            Files.createDirectories(folder);
            String stamp = Instant.now().toString().replace(":", "-");
            eventFile = folder.resolve("dialog-" + stamp + "-" + SESSION + ".jsonl");
        }
        try (BufferedWriter out = Files.newBufferedWriter(eventFile, StandardCharsets.UTF_8,
                StandardOpenOption.CREATE, StandardOpenOption.APPEND)) {
            out.write(line);
            out.write("\n");
        }
    }

    // SeresAgent 모드와 같은 폴더: config/seresagent.json 의 dataDirectory, 없으면 게임폴더/seresagent
    private static Path dataFolder() {
        Path game = FabricLoader.getInstance().getGameDir();
        try {
            String config = Files.readString(game.resolve("config").resolve("seresagent.json"), StandardCharsets.UTF_8);
            Matcher m = Pattern.compile("\"dataDirectory\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\"").matcher(config);
            if (m.find()) {
                String value = m.group(1).replace("\\\\", "\\").replace("\\\"", "\"");
                if (!value.isBlank()) return game.resolve(value);
            }
        } catch (Exception ignored) {
        }
        return game.resolve("seresagent");
    }

    private static String escape(String s) {
        StringBuilder b = new StringBuilder();
        for (char ch : s.toCharArray()) {
            switch (ch) {
                case '"' -> b.append("\\\"");
                case '\\' -> b.append("\\\\");
                case '\n' -> b.append("\\n");
                case '\r' -> b.append("\\r");
                case '\t' -> b.append("\\t");
                default -> {
                    if (ch < 0x20) b.append(String.format("\\u%04x", (int) ch));
                    else b.append(ch);
                }
            }
        }
        return b.toString();
    }
}
