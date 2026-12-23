import html
import threading
import time
import traceback
import urllib.request
import os

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.utils import platform

# Se o servidor interno morrer na subida, o erro fica guardado aqui para
# aparecer na tela em vez de o app ficar preso no carregamento.
FLASK_ERRO = {"traceback": None}

def run_flask():
    try:
        from app import app
        app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
    except Exception:
        FLASK_ERRO["traceback"] = traceback.format_exc()

class MainApp(App):
    def build(self):
        # 1. Permissoes em tempo de execucao no Android
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([
                    Permission.CAMERA,
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE
                ])
            except Exception:
                # Permissão negada/indisponível não pode impedir o app de abrir.
                pass

        # 2. Inicia o Flask local em background. Ele continua subindo
        # mesmo com servidor configurado: é o modo reserva e é por ele
        # (Configurações) que o endereço do servidor é mudado.
        flask_thread = threading.Thread(target=run_flask)
        flask_thread.daemon = True
        flask_thread.start()

        # Destino: servidor HTTPS configurado ou, padrão/reserva, local.
        # Endereço guardado inválido nunca impede o app de abrir.
        try:
            import servidor_config
            url = servidor_config.url_destino()
        except Exception:
            url = "http://127.0.0.1:5000"
        modo_local = url == "http://127.0.0.1:5000"

        # 3. Configura e exibe o WebView de imediato
        if platform == "android":
            from jnius import autoclass
            from android.runnable import run_on_ui_thread

            WebView = autoclass("android.webkit.WebView")
            activity = autoclass("org.kivy.android.PythonActivity").mActivity

            # Classes Java auxiliares: se alguma não estiver no APK, o app
            # abre com o WebView padrão em vez de fechar na inicialização.
            def autoclass_opcional(nome, padrao=None):
                try:
                    return autoclass(nome)
                except Exception:
                    return padrao

            CustomWebViewClient = autoclass_opcional(
                "org.cadeteeday.manutencaopro.CustomWebViewClient",
                autoclass("android.webkit.WebViewClient"),
            )
            CustomWebChromeClient = autoclass_opcional(
                "org.cadeteeday.manutencaopro.CustomWebChromeClient",
                autoclass("android.webkit.WebChromeClient"),
            )
            PrintBridge = autoclass_opcional(
                "org.cadeteeday.manutencaopro.PrintBridge"
            )

            @run_on_ui_thread
            def setup_webview():
                webview = WebView(activity)
                settings = webview.getSettings()

                settings.setJavaScriptEnabled(True)
                settings.setDomStorageEnabled(True)
                settings.setDatabaseEnabled(True)
                settings.setAllowFileAccess(True)
                settings.setAllowContentAccess(True)
                settings.setAllowFileAccessFromFileURLs(True)
                settings.setAllowUniversalAccessFromFileURLs(True)
                settings.setMediaPlaybackRequiresUserGesture(False)

                # Mantem o suporte a impressao, whatsapp e camara/galeria.
                # Cliente personalizado recebe a activity; o padrão, não.
                def instanciar(classe):
                    try:
                        return classe(activity)
                    except Exception:
                        return classe()

                webview.setWebViewClient(instanciar(CustomWebViewClient))
                webview.setWebChromeClient(instanciar(CustomWebChromeClient))
                if PrintBridge is not None:
                    try:
                        webview.addJavascriptInterface(
                            PrintBridge(activity, webview), "AndroidPrint"
                        )
                    except Exception:
                        pass

                # Exibe um ecra de arranque rapido enquanto o Flask termina de subir
                loading_screen = """
                <!DOCTYPE html>
                <html>
                <head>
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                    <style>
                        body {
                            margin: 0;
                            display: flex;
                            flex-direction: column;
                            justify-content: center;
                            align-items: center;
                            height: 100vh;
                            background-color: #121212;
                            color: #ffffff;
                            font-family: -apple-system, sans-serif;
                        }
                        .loader {
                            width: 38px;
                            height: 38px;
                            border: 3px solid rgba(255, 255, 255, 0.15);
                            border-top-color: #2563eb;
                            border-radius: 50%;
                            animation: spin 0.75s linear infinite;
                            margin-bottom: 14px;
                        }
                        @keyframes spin {
                            to { transform: rotate(360deg); }
                        }
                        p { font-size: 14px; opacity: 0.8; letter-spacing: 0.3px; }
                    </style>
                </head>
                <body>
                    <div class="loader"></div>
                    <p>A iniciar o Manutenção Pro...</p>
                </body>
                </html>
                """
                webview.loadDataWithBaseURL(None, loading_screen, "text/html", "UTF-8", None)
                activity.setContentView(webview)

                # Thread de verificacao que nao congela a interface grafica.
                # /ping não toca no banco nem na sessão: só diz que subiu.
                def mostrar_erro(titulo, detalhe, botoes=""):
                    pagina = (
                        "<!DOCTYPE html><html><head><meta name='viewport'"
                        " content='width=device-width, initial-scale=1.0'>"
                        "</head><body style='font-family:sans-serif;"
                        "padding:20px;color:#991b1b;'>"
                        f"<h3>{html.escape(titulo)}</h3>"
                        "<pre style='background:#fee2e2;padding:12px;"
                        "border-radius:8px;font-size:11px;overflow-x:auto;"
                        f"white-space:pre-wrap;'>{html.escape(detalhe)}</pre>"
                        + botoes +
                        "<p>Feche e abra o aplicativo de novo. Se continuar,"
                        " mande uma foto desta tela.</p></body></html>"
                    )

                    @run_on_ui_thread
                    def load_error_page():
                        webview.loadDataWithBaseURL(
                            None, pagina, "text/html", "UTF-8", None
                        )
                    load_error_page()

                def check_server_and_open():
                    # Local pode demorar na primeira subida; servidor
                    # configurado ou responde logo ou mostramos a saída
                    # para o modo local, sem ficar preso no carregamento.
                    tentativas = 240 if modo_local else 60
                    for _ in range(tentativas):
                        if modo_local and FLASK_ERRO["traceback"]:
                            mostrar_erro(
                                "O servidor interno não iniciou",
                                FLASK_ERRO["traceback"],
                            )
                            return
                        try:
                            urllib.request.urlopen(
                                url + "/ping", timeout=2 if not modo_local else 0.5
                            )

                            @run_on_ui_thread
                            def load_final_page():
                                webview.loadUrl(url)
                            load_final_page()
                            return
                        except Exception:
                            time.sleep(0.25)
                    if modo_local:
                        mostrar_erro(
                            "O aplicativo demorou demais para iniciar",
                            "O servidor interno não respondeu em 3 minutos."
                            " Pode ser banco de dados travado ou a porta 5000"
                            " ocupada por outra instância.",
                        )
                    else:
                        botoes = (
                            "<p><a href='" + html.escape(url, quote=True) + "'"
                            " style='display:block;padding:14px;margin:10px 0;"
                            "background:#00639b;color:#fff;text-align:center;"
                            "border-radius:24px;text-decoration:none;"
                            "font-weight:bold;'>Tentar o servidor de novo</a>"
                            "<a href='http://127.0.0.1:5000/configuracoes'"
                            " style='display:block;padding:14px;margin:10px 0;"
                            "background:#e0edff;color:#004c78;text-align:center;"
                            "border-radius:24px;text-decoration:none;"
                            "font-weight:bold;'>Abrir em modo local e conferir"
                            " o endereço</a></p>"
                        )
                        mostrar_erro(
                            "Servidor não respondeu",
                            "Não deu para conectar em " + url + ". Confira a"
                            " internet e o endereço. Os dados do modo local"
                            " continuam neste aparelho.",
                            botoes=botoes,
                        )

                poll_thread = threading.Thread(target=check_server_and_open)
                poll_thread.daemon = True
                poll_thread.start()

            setup_webview()

        return BoxLayout()

if __name__ == "__main__":
    MainApp().run()
