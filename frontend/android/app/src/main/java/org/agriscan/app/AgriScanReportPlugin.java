package org.agriscan.app;

import android.app.Activity;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.pdf.PdfDocument;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.print.PrintAttributes;
import android.print.PrintDocumentAdapter;
import android.print.PrintManager;
import android.provider.MediaStore;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import androidx.core.content.FileProvider;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;

@CapacitorPlugin(name = "AgriScanReport")
public class AgriScanReportPlugin extends Plugin {

    private static final int A4_POINT_WIDTH = 595;
    private static final int A4_POINT_HEIGHT = 842;
    private static final int RENDER_WIDTH_PX = 794;

    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    @PluginMethod
    public void exportPdf(PluginCall call) {
        String html = call.getString("html", "");
        String rawName = call.getString("fileName", "AgriScan_Report.pdf");
        String title = call.getString("title", "AgriScan Assessment Report");
        String actionMode = call.getString("mode", "save"); // "save" | "share" | "open"
        String shareText = call.getString("shareText", "");

        if (html == null || html.trim().isEmpty()) {
            call.reject("Report HTML content is required.");
            return;
        }

        final String fileName = sanitizeFileName(rawName);
        final Activity activity = getActivity();
        if (activity == null) {
            call.reject("Android activity is not available.");
            return;
        }

        mainHandler.post(() -> {
            try {
                WebView.enableSlowWholeDocumentDraw();
                final ViewGroup rootContainer = activity.findViewById(android.R.id.content);
                if (rootContainer == null) {
                    call.reject("Root container unavailable.");
                    return;
                }

                final FrameLayout hiddenHost = new FrameLayout(activity);
                hiddenHost.setAlpha(0.01f);
                hiddenHost.setClickable(false);
                hiddenHost.setFocusable(false);

                final WebView offscreenWeb = new WebView(activity);
                WebSettings settings = offscreenWeb.getSettings();
                settings.setJavaScriptEnabled(false);
                settings.setAllowFileAccess(false);
                settings.setDefaultTextEncodingName("utf-8");
                settings.setLoadWithOverviewMode(true);
                settings.setUseWideViewPort(true);

                hiddenHost.addView(offscreenWeb, new FrameLayout.LayoutParams(
                    RENDER_WIDTH_PX,
                    ViewGroup.LayoutParams.WRAP_CONTENT
                ));
                rootContainer.addView(hiddenHost, new ViewGroup.LayoutParams(
                    RENDER_WIDTH_PX,
                    1200
                ));

                offscreenWeb.setWebViewClient(new WebViewClient() {
                    private boolean handled = false;

                    @Override
                    public void onPageFinished(WebView view, String url) {
                        if (handled) return;
                        handled = true;
                        mainHandler.postDelayed(() -> {
                            try {
                                renderWebViewToPdfAndDispatch(
                                    activity,
                                    rootContainer,
                                    hiddenHost,
                                    offscreenWeb,
                                    fileName,
                                    title,
                                    actionMode,
                                    shareText,
                                    call
                                );
                            } catch (Exception ex) {
                                safelyRemoveView(rootContainer, hiddenHost);
                                call.reject("Failed to generate PDF: " + ex.getMessage());
                            }
                        }, 320);
                    }
                });

                offscreenWeb.loadDataWithBaseURL(null, html, "text/html", "UTF-8", null);
            } catch (Exception ex) {
                call.reject("Unable to initialize PDF renderer: " + ex.getMessage());
            }
        });
    }

    @PluginMethod
    public void printReport(PluginCall call) {
        String html = call.getString("html", "");
        String title = call.getString("title", "AgriScan Assessment Report");
        if (html == null || html.trim().isEmpty()) {
            call.reject("Report HTML content is required.");
            return;
        }
        Activity activity = getActivity();
        if (activity == null) {
            call.reject("Activity unavailable.");
            return;
        }

        mainHandler.post(() -> {
            try {
                final WebView printWebView = new WebView(activity);
                printWebView.getSettings().setDefaultTextEncodingName("utf-8");
                printWebView.setWebViewClient(new WebViewClient() {
                    @Override
                    public void onPageFinished(WebView view, String url) {
                        PrintManager pm = (PrintManager) activity.getSystemService(Context.PRINT_SERVICE);
                        if (pm != null) {
                            PrintDocumentAdapter adapter = printWebView.createPrintDocumentAdapter(title);
                            PrintAttributes attrs = new PrintAttributes.Builder()
                                .setMediaSize(PrintAttributes.MediaSize.ISO_A4)
                                .setMinMargins(PrintAttributes.Margins.NO_MARGINS)
                                .build();
                            pm.print(title, adapter, attrs);
                            JSObject res = new JSObject();
                            res.put("started", true);
                            call.resolve(res);
                        } else {
                            call.reject("Android PrintManager unavailable.");
                        }
                    }
                });
                printWebView.loadDataWithBaseURL(null, html, "text/html", "UTF-8", null);
            } catch (Exception ex) {
                call.reject("Unable to start print job: " + ex.getMessage());
            }
        });
    }

    @PluginMethod
    public void shareText(PluginCall call) {
        String title = call.getString("title", "AgriScan Assessment Summary");
        String text = call.getString("text", "");
        Activity activity = getActivity();
        if (activity == null) {
            call.reject("Activity unavailable.");
            return;
        }

        Intent intent = new Intent(Intent.ACTION_SEND);
        intent.setType("text/plain");
        intent.putExtra(Intent.EXTRA_SUBJECT, title);
        intent.putExtra(Intent.EXTRA_TEXT, text);
        activity.startActivity(Intent.createChooser(intent, title));

        JSObject res = new JSObject();
        res.put("shared", true);
        call.resolve(res);
    }

    private void renderWebViewToPdfAndDispatch(
        Activity activity,
        ViewGroup rootContainer,
        FrameLayout hiddenHost,
        WebView webView,
        String fileName,
        String title,
        String mode,
        String shareText,
        PluginCall call
    ) {
        try {
            webView.measure(
                View.MeasureSpec.makeMeasureSpec(RENDER_WIDTH_PX, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED)
            );
            int measuredHeight = Math.max(webView.getMeasuredHeight(), (int) (webView.getContentHeight() * activity.getResources().getDisplayMetrics().density));
            if (measuredHeight <= 0) {
                measuredHeight = (int) ((RENDER_WIDTH_PX * (double) A4_POINT_HEIGHT) / A4_POINT_WIDTH);
            }
            webView.layout(0, 0, RENDER_WIDTH_PX, measuredHeight);

            float scale = (float) A4_POINT_WIDTH / (float) RENDER_WIDTH_PX;
            int scaledPageContentHeight = Math.max(1, (int) Math.floor(A4_POINT_HEIGHT / scale));
            int totalPages = Math.max(1, (int) Math.ceil((double) measuredHeight / (double) scaledPageContentHeight));

            PdfDocument pdf = new PdfDocument();
            for (int pageIndex = 0; pageIndex < totalPages; pageIndex++) {
                PdfDocument.PageInfo pageInfo = new PdfDocument.PageInfo.Builder(
                    A4_POINT_WIDTH,
                    A4_POINT_HEIGHT,
                    pageIndex + 1
                ).create();
                PdfDocument.Page page = pdf.startPage(pageInfo);
                Canvas canvas = page.getCanvas();
                canvas.save();
                canvas.scale(scale, scale);
                canvas.translate(0, -pageIndex * scaledPageContentHeight);
                webView.draw(canvas);
                canvas.restore();
                pdf.finishPage(page);
            }

            ByteArrayOutputStream baos = new ByteArrayOutputStream();
            pdf.writeTo(baos);
            pdf.close();
            byte[] pdfBytes = baos.toByteArray();

            File privateDir = new File(activity.getFilesDir(), "reports");
            if (!privateDir.exists()) {
                privateDir.mkdirs();
            }
            File privateFile = new File(privateDir, fileName);
            try (FileOutputStream fos = new FileOutputStream(privateFile)) {
                fos.write(pdfBytes);
            }

            String savedLocation = privateFile.getAbsolutePath();
            String downloadsPath = null;
            if ("save".equals(mode)) {
                downloadsPath = writeToDownloadsMediaStore(activity, fileName, pdfBytes);
            }

            Uri contentUri = FileProvider.getUriForFile(
                activity,
                activity.getPackageName() + ".fileprovider",
                privateFile
            );

            if ("share".equals(mode)) {
                Intent shareIntent = new Intent(Intent.ACTION_SEND);
                shareIntent.setType("application/pdf");
                shareIntent.putExtra(Intent.EXTRA_SUBJECT, title);
                if (shareText != null && !shareText.isEmpty()) {
                    shareIntent.putExtra(Intent.EXTRA_TEXT, shareText);
                }
                shareIntent.putExtra(Intent.EXTRA_STREAM, contentUri);
                shareIntent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                activity.startActivity(Intent.createChooser(shareIntent, title));
            } else if ("open".equals(mode)) {
                Intent viewIntent = new Intent(Intent.ACTION_VIEW);
                viewIntent.setDataAndType(contentUri, "application/pdf");
                viewIntent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                activity.startActivity(Intent.createChooser(viewIntent, title));
            }

            JSObject result = new JSObject();
            result.put("fileName", fileName);
            result.put("filePath", savedLocation);
            result.put("downloadsUri", downloadsPath);
            result.put("contentUri", contentUri.toString());
            result.put("pages", totalPages);
            call.resolve(result);
        } catch (Exception ex) {
            call.reject("PDF export failed: " + ex.getMessage());
        } finally {
            safelyRemoveView(rootContainer, hiddenHost);
        }
    }

    private String writeToDownloadsMediaStore(Activity activity, String fileName, byte[] pdfBytes) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
            return null;
        }
        try {
            ContentResolver resolver = activity.getContentResolver();
            ContentValues values = new ContentValues();
            values.put(MediaStore.Downloads.DISPLAY_NAME, fileName);
            values.put(MediaStore.Downloads.MIME_TYPE, "application/pdf");
            values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/AgriScan");
            Uri uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
            if (uri != null) {
                try (OutputStream os = resolver.openOutputStream(uri)) {
                    if (os != null) {
                        os.write(pdfBytes);
                        return uri.toString();
                    }
                }
            }
        } catch (Exception ignored) {
            // App-private report + FileProvider share remain available without external permissions
        }
        return null;
    }

    private void safelyRemoveView(ViewGroup parent, View child) {
        try {
            parent.removeView(child);
        } catch (Exception ignored) {}
    }

    private String sanitizeFileName(String name) {
        String clean = (name == null ? "AgriScan_Report.pdf" : name).replaceAll("[^a-zA-Z0-9._-]", "_");
        if (!clean.toLowerCase().endsWith(".pdf")) {
            clean = clean + ".pdf";
        }
        return clean;
    }
}
