import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.concurrent.FutureTask;
import javafx.application.Application;
import javafx.application.Platform;
import javafx.embed.swing.SwingFXUtils;
import javafx.scene.Scene;
import javafx.scene.web.WebView;
import javafx.stage.Stage;
import javax.imageio.ImageIO;

/** Browser automation bridge. Commands come from the local test runner. */
public class BrowserCapture extends Application {
    private WebView browser;

    public void start(Stage stage) {
        browser = new WebView();
        stage.setScene(new Scene(browser, 1440, 1000));
        stage.setOpacity(0);
        stage.show();
        browser.getEngine().load(getParameters().getRaw().get(0));
        Thread commands = new Thread(this::listen);
        commands.setDaemon(true);
        commands.start();
    }

    private void listen() {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        try {
            String line;
            while ((line = in.readLine()) != null) {
                if (line.equals("quit")) break;
                String[] words = line.split(" ", 2);
                String value = new String(Base64.getDecoder().decode(words[1]), StandardCharsets.UTF_8);
                FutureTask<String> work = new FutureTask<>(() -> {
                    if (words[0].equals("image")) {
                        ImageIO.write(SwingFXUtils.fromFXImage(browser.snapshot(null, null), null), "png", new File(value));
                        return "saved";
                    }
                    Object result = browser.getEngine().executeScript(value);
                    return String.valueOf(result);
                });
                Platform.runLater(work);
                try {
                    String result = work.get();
                    System.out.println("OK " + Base64.getEncoder().encodeToString(result.getBytes(StandardCharsets.UTF_8)));
                } catch (Exception e) {
                    System.out.println("ERROR " + e.getMessage());
                }
                System.out.flush();
            }
        } catch (IOException e) {
            System.err.println(e);
        } finally {
            Platform.exit();
        }
    }

    public static void main(String[] args) { launch(args); }
}

