package org.agriscan.app;

import android.Manifest;
import android.content.Intent;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;
import java.util.ArrayList;

@CapacitorPlugin(
    name = "AgriScanVoice",
    permissions = {
        @Permission(strings = { Manifest.permission.RECORD_AUDIO }, alias = "microphone"),
        @Permission(strings = { Manifest.permission.CAMERA }, alias = "camera")
    }
)
public class AgriScanVoicePlugin extends Plugin {

    private SpeechRecognizer speechRecognizer;
    private volatile boolean isListening = false;

    @PluginMethod
    public void isRecognitionAvailable(PluginCall call) {
        boolean available = SpeechRecognizer.isRecognitionAvailable(getContext());
        JSObject ret = new JSObject();
        ret.put("available", available);
        call.resolve(ret);
    }

    @PluginMethod
    public void checkAudioPermissions(PluginCall call) {
        JSObject ret = new JSObject();
        ret.put("microphone", getPermissionState("microphone").toString());
        ret.put("camera", getPermissionState("camera").toString());
        call.resolve(ret);
    }

    @PluginMethod
    public void ensureCameraPermission(PluginCall call) {
        if (getPermissionState("camera") == PermissionState.GRANTED) {
            JSObject ret = new JSObject();
            ret.put("granted", true);
            call.resolve(ret);
            return;
        }
        requestPermissionForAlias("camera", call, "cameraPermissionCallback");
    }

    @PermissionCallback
    private void cameraPermissionCallback(PluginCall call) {
        boolean granted = getPermissionState("camera") == PermissionState.GRANTED;
        JSObject ret = new JSObject();
        ret.put("granted", granted);
        call.resolve(ret);
    }

    @PluginMethod
    public void startListening(PluginCall call) {
        if (!SpeechRecognizer.isRecognitionAvailable(getContext())) {
            call.reject("Native speech recognition service is unavailable on this device.", "unavailable");
            return;
        }

        if (getPermissionState("microphone") != PermissionState.GRANTED) {
            requestPermissionForAlias("microphone", call, "micPermissionCallback");
            return;
        }

        beginRecognitionOnMainThread(call);
    }

    @PermissionCallback
    private void micPermissionCallback(PluginCall call) {
        if (getPermissionState("microphone") == PermissionState.GRANTED) {
            beginRecognitionOnMainThread(call);
        } else {
            call.reject("Microphone permission was denied.", "permission_denied");
        }
    }

    private void beginRecognitionOnMainThread(PluginCall call) {
        String lang = call.getString("lang", "en-IN");
        boolean partialResults = call.getBoolean("partialResults", true);

        getActivity().runOnUiThread(() -> {
            try {
                destroyRecognizerLocked();

                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(getContext());
                speechRecognizer.setRecognitionListener(new RecognitionListener() {
                    @Override
                    public void onReadyForSpeech(Bundle params) {
                        isListening = true;
                        notifyListeners("speechReady", new JSObject());
                    }

                    @Override
                    public void onBeginningOfSpeech() {}

                    @Override
                    public void onRmsChanged(float rmsdB) {}

                    @Override
                    public void onBufferReceived(byte[] buffer) {}

                    @Override
                    public void onEndOfSpeech() {
                        isListening = false;
                        notifyListeners("speechEnd", new JSObject());
                    }

                    @Override
                    public void onError(int error) {
                        isListening = false;
                        JSObject payload = new JSObject();
                        payload.put("code", error);
                        payload.put("message", mapRecognizerError(error));
                        notifyListeners("speechError", payload);
                    }

                    @Override
                    public void onResults(Bundle results) {
                        isListening = false;
                        ArrayList<String> matches = results != null
                            ? results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                            : null;
                        String text = (matches != null && !matches.isEmpty()) ? matches.get(0) : "";
                        JSObject payload = new JSObject();
                        payload.put("transcript", text);
                        payload.put("isFinal", true);
                        notifyListeners("speechResult", payload);
                    }

                    @Override
                    public void onPartialResults(Bundle partial) {
                        if (!isListening) return;
                        ArrayList<String> matches = partial != null
                            ? partial.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                            : null;
                        if (matches != null && !matches.isEmpty()) {
                            JSObject payload = new JSObject();
                            payload.put("transcript", matches.get(0));
                            payload.put("isFinal", false);
                            notifyListeners("speechPartialResults", payload);
                        }
                    }

                    @Override
                    public void onEvent(int eventType, Bundle params) {}
                });

                Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, lang);
                intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, partialResults);
                intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);

                speechRecognizer.startListening(intent);
                JSObject ok = new JSObject();
                ok.put("started", true);
                ok.put("lang", lang);
                call.resolve(ok);
            } catch (Exception ex) {
                isListening = false;
                call.reject("Could not start Android SpeechRecognizer: " + ex.getMessage(), "start_failed");
            }
        });
    }

    @PluginMethod
    public void stopListening(PluginCall call) {
        getActivity().runOnUiThread(() -> {
            destroyRecognizerLocked();
            call.resolve();
        });
    }

    private void destroyRecognizerLocked() {
        isListening = false;
        if (speechRecognizer != null) {
            try {
                speechRecognizer.cancel();
            } catch (Exception ignored) {}
            try {
                speechRecognizer.destroy();
            } catch (Exception ignored) {}
            speechRecognizer = null;
        }
    }

    @Override
    protected void handleOnPause() {
        super.handleOnPause();
        if (getActivity() != null) {
            getActivity().runOnUiThread(this::destroyRecognizerLocked);
        }
    }

    @Override
    protected void handleOnDestroy() {
        if (getActivity() != null) {
            getActivity().runOnUiThread(this::destroyRecognizerLocked);
        }
        super.handleOnDestroy();
    }

    private static String mapRecognizerError(int code) {
        switch (code) {
            case SpeechRecognizer.ERROR_AUDIO:
                return "audio_error";
            case SpeechRecognizer.ERROR_CLIENT:
                return "client_error";
            case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                return "permission_denied";
            case SpeechRecognizer.ERROR_NETWORK:
            case SpeechRecognizer.ERROR_NETWORK_TIMEOUT:
                return "network_error";
            case SpeechRecognizer.ERROR_NO_MATCH:
                return "no_match";
            case SpeechRecognizer.ERROR_RECOGNIZER_BUSY:
                return "busy";
            case SpeechRecognizer.ERROR_SERVER:
                return "server_error";
            case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                return "speech_timeout";
            default:
                return "unknown_error";
        }
    }
}
