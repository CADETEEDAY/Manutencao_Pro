package org.cadeteeday.manutencaopro;

import android.app.Activity;
import android.content.ClipData;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.provider.OpenableColumns;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import org.kivy.android.PythonActivity;

import java.io.InputStream;
import java.util.List;

public class CustomWebChromeClient extends WebChromeClient {
    private Activity activity;
    public ValueCallback<Uri[]> filePathCallback;
    public static final int REQUEST_CODE = 1001;
    // Uri criada no MediaStore para a câmera gravar a foto em tamanho real.
    // Sem FileProvider: o Buildozer não tem token confiável para registrar
    // um provider dentro de <application>, e o MediaStore dispensa isso.
    private Uri pendingCameraUri;

    public CustomWebChromeClient(Activity activity) {
        this.activity = activity;
        // Se o Android recriou a activity enquanto a câmera estava
        // aberta, a Uri pendente se perdeu da memória e a foto ficou
        // presa em IS_PENDING. Publica a órfã: ela aparece na galeria
        // e dá para anexar pelo botão Galeria, em vez de sumir.
        try {
            String orfa = activity.getSharedPreferences("camera_pendente", Activity.MODE_PRIVATE)
                    .getString("uri", null);
            if (orfa != null) {
                Uri uriOrfa = Uri.parse(orfa);
                publicarFoto(uriOrfa);
                if (!fotoGravada(uriOrfa)) {
                    activity.getContentResolver().delete(uriOrfa, null, null);
                }
                salvarUriPendente(null);
            }
        } catch (Exception ignored) {
        }
        if (activity instanceof PythonActivity) {
            ((PythonActivity) activity).registerActivityResultListener(new PythonActivity.ActivityResultListener() {
                @Override
                public void onActivityResult(int requestCode, int resultCode, Intent data) {
                    if (requestCode != REQUEST_CODE) return;
                    if (filePathCallback == null) {
                        limparFotoPendente();
                        return;
                    }
                    Uri[] results = null;
                    if (pendingCameraUri != null) {
                        // Câmera: o resultado costuma vir sem data; a foto
                        // está na Uri que passamos em EXTRA_OUTPUT.
                        // Publica ANTES de conferir: com IS_PENDING=1 a
                        // coluna SIZE pode vir 0/nula mesmo com a foto
                        // gravada, e a checagem antiga apagava a foto e
                        // devolvia null ao WebView (build-194: câmera
                        // abria, mas nada aparecia no chamado).
                        // Também não exige RESULT_OK: algumas câmeras
                        // (Xiaomi/Poco) voltam RESULT_CANCELED mesmo
                        // tendo gravado; quem decide são os bytes.
                        Uri cameraUri = pendingCameraUri;
                        pendingCameraUri = null;
                        salvarUriPendente(null);
                        publicarFoto(cameraUri);
                        if (fotoGravada(cameraUri)) {
                            results = new Uri[]{cameraUri};
                        } else {
                            try {
                                activity.getContentResolver().delete(cameraUri, null, null);
                            } catch (Exception ignored) {
                            }
                            // Câmera que ignorou o EXTRA_OUTPUT e salvou
                            // por conta própria devolve a Uri no data.
                            results = resultadosDoIntent(data);
                        }
                    } else if (resultCode == Activity.RESULT_OK) {
                        results = resultadosDoIntent(data);
                    }
                    filePathCallback.onReceiveValue(results);
                    filePathCallback = null;
                }
            });
        }
    }

    @Override
    public boolean onShowFileChooser(WebView webView, ValueCallback<Uri[]> filePathCallback, FileChooserParams fileChooserParams) {
        if (this.filePathCallback != null) {
            this.filePathCallback.onReceiveValue(null);
        }
        limparFotoPendente();
        this.filePathCallback = filePathCallback;

        // "Tirar Foto" no HTML é <input capture>: o WebView avisa pelo
        // isCaptureEnabled(). Antes isso era ignorado e createIntent()
        // abria sempre o seletor de fotos (galeria).
        if (fileChooserParams.isCaptureEnabled() && abrirCamera()) {
            return true;
        }

        try {
            // "Galeria" (sem capture): seletor nativo de arquivos/fotos.
            Intent intent = fileChooserParams.createIntent();
            activity.startActivityForResult(intent, REQUEST_CODE);
            return true;
        } catch (Exception e) {
            Intent fallbackIntent = new Intent(Intent.ACTION_GET_CONTENT);
            fallbackIntent.addCategory(Intent.CATEGORY_OPENABLE);
            fallbackIntent.setType("image/*");
            try {
                activity.startActivityForResult(Intent.createChooser(fallbackIntent, "Selecionar Imagem"), REQUEST_CODE);
                return true;
            } catch (Exception ex) {
                this.filePathCallback = null;
                return false;
            }
        }
    }

    private boolean abrirCamera() {
        Intent intent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        if (intent.resolveActivity(activity.getPackageManager()) == null) {
            return false; // sem app de câmera: cai para a galeria
        }
        Uri uri = criarUriFoto();
        if (uri == null) {
            return false;
        }
        pendingCameraUri = uri;
        salvarUriPendente(uri);
        intent.putExtra(MediaStore.EXTRA_OUTPUT, uri);
        intent.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        intent.setClipData(ClipData.newRawUri("", uri));
        // Alguns aparelhos só respeitam a permissão concedida pacote a pacote.
        List<ResolveInfo> cameras = activity.getPackageManager()
                .queryIntentActivities(intent, PackageManager.MATCH_DEFAULT_ONLY);
        for (ResolveInfo camera : cameras) {
            activity.grantUriPermission(camera.activityInfo.packageName, uri,
                    Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                            | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        }
        try {
            activity.startActivityForResult(intent, REQUEST_CODE);
            return true;
        } catch (Exception e) {
            limparFotoPendente();
            pendingCameraUri = null;
            return false;
        }
    }

    private Uri criarUriFoto() {
        try {
            ContentValues values = new ContentValues();
            values.put(MediaStore.Images.Media.DISPLAY_NAME,
                    "manutencao_" + System.currentTimeMillis() + ".jpg");
            values.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                values.put(MediaStore.Images.Media.RELATIVE_PATH,
                        Environment.DIRECTORY_PICTURES + "/ManutencaoPro");
                values.put(MediaStore.Images.Media.IS_PENDING, 1);
            }
            ContentResolver resolver = activity.getContentResolver();
            return resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
        } catch (Exception e) {
            return null;
        }
    }

    private Uri[] resultadosDoIntent(Intent data) {
        if (data == null) return null;
        if (data.getData() != null) {
            return new Uri[]{data.getData()};
        }
        if (data.getClipData() != null && data.getClipData().getItemCount() > 0) {
            int count = data.getClipData().getItemCount();
            Uri[] results = new Uri[count];
            for (int i = 0; i < count; i++) {
                results[i] = data.getClipData().getItemAt(i).getUri();
            }
            return results;
        }
        return null;
    }

    private boolean fotoGravada(Uri uri) {
        // Bytes de verdade, não a coluna SIZE: ela pode estar 0/nula
        // até o MediaStore atualizar, mesmo com a foto já gravada.
        InputStream in = null;
        try {
            in = activity.getContentResolver().openInputStream(uri);
            if (in != null && in.read() != -1) {
                return true;
            }
        } catch (Exception ignored) {
        } finally {
            if (in != null) {
                try { in.close(); } catch (Exception ignored) { }
            }
        }
        Cursor cursor = null;
        try {
            cursor = activity.getContentResolver()
                    .query(uri, new String[]{OpenableColumns.SIZE}, null, null, null);
            return cursor != null && cursor.moveToFirst()
                    && !cursor.isNull(0) && cursor.getLong(0) > 0;
        } catch (Exception e) {
            return false;
        } finally {
            if (cursor != null) cursor.close();
        }
    }

    private void publicarFoto(Uri uri) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return;
        try {
            ContentValues values = new ContentValues();
            values.put(MediaStore.Images.Media.IS_PENDING, 0);
            activity.getContentResolver().update(uri, values, null, null);
        } catch (Exception ignored) {
        }
    }

    private void salvarUriPendente(Uri uri) {
        try {
            activity.getSharedPreferences("camera_pendente", Activity.MODE_PRIVATE)
                    .edit()
                    .putString("uri", uri == null ? null : uri.toString())
                    .apply();
        } catch (Exception ignored) {
        }
    }

    private void limparFotoPendente() {
        salvarUriPendente(null);
        if (pendingCameraUri == null) return;
        try {
            activity.getContentResolver().delete(pendingCameraUri, null, null);
        } catch (Exception ignored) {
        }
        pendingCameraUri = null;
    }
}
