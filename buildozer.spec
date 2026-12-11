[app]
title = Расписание
package.name = lox
package.domain = com.school
source.dir = .
source.include_exts = py
source.exclude_dirs = src,res,.github,bin
version = 1.0
requirements = python3,kivy==2.3.0,pyjnius
orientation = portrait
fullscreen = 0
android.api = 33
android.minapi = 26
android.build_tools = 33.0.2
android.archs = arm64-v8a
android.accept_sdk_license = True
android.add_src = src
android.add_resources = res
android.extra_manifest_application_arguments = extra_manifest.xml
icon.filename = icon.png
android.permissions = WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE
android.ndk = 25b

[buildozer]
log_level = 2
warn_on_root = 0
