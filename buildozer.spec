[app]

# (str) Titulo da aplicacao
title = Manutencao Pro

# (str) Nome do pacote
package.name = manutencaopro

# (str) Dominio do pacote
package.domain = org.cadeteeday

# (str) Diretorio raiz do codigo
source.dir = .

# (list) Extensoes incluidas no pacote
source.include_exts = py,png,jpg,kv,atlas,html,css,js,db,sqlite3,xml

# (str) Versao atualizada para permitir instalacao direta
version = 1.0.1

# (list) Dependencias da aplicacao
requirements = python3,kivy,flask,jinja2,werkzeug,markupsafe,itsdangerous,pyjnius,android

# (str) Orientacao do ecra
orientation = portrait

# (list) Permissoes do Android
android.permissions = INTERNET,ACCESS_NETWORK_STATE,CAMERA,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES

# (str) Diretorio contendo arquivos Java auxiliares (Camera, Galeria, WhatsApp e Impressao)
android.add_src = src

# Cleartext (HTTP) liberado so para o servidor local 127.0.0.1/localhost,
# senao o WebView bloqueia com ERR_CLEARTEXT_NOT_PERMITTED e o app nao abre.
android.res_xml = res/xml/network_security_config.xml
# android.manifest.network_security_config NAO e token do Buildozer (ignorado);
# a referencia no <application> vai via extra_manifest_application_arguments.
android.extra_manifest_application_arguments = manifest_application_arguments.xml

# (int) APIs do Android (34 compativel com as exigencias recentes do sistema)
android.minapi = 21
android.api = 34

# (str) Versao compativel do NDK
android.ndk = 25b

# (list) Arquitetura suportada (64 bits moderna)
android.archs = arm64-v8a

# (str) Formato do release: apk instalavel direto (padrao do Buildozer e aab,
# que nao instala no aparelho e quebrava a publicacao do APK na release)
android.release_artifact = apk

# (bool) Manter tela ligada
android.wakelock = False

# (bool) Aceitar licenca do SDK Android
android.accept_sdk_license = True

# (bool) Tela cheia
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 0
