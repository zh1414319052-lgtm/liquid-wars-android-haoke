; SPDX-License-Identifier: GPL-3.0-or-later
; Inno Setup 6 Bilingual Formal Installer for Liquid Wars OS 2.16 (Windows x64 Haoke Edition)

#ifndef StageDir
  #define StageDir "stage"
#endif
#ifndef OutDir
  #define OutDir "out"
#endif

[Setup]
AppId={{F2A585B8-4FBF-5B85-8800-4C4951554944}
AppName={cm:AppDisplayName}
AppVersion=2.16
AppVerName={cm:AppDisplayName} 2.16
AppPublisher=Haoke Tools
AppPublisherURL=https://haoke.org
AppSupportURL=https://www.haoke.org/software/f2a585b84fbf5b85?platform=windows
AppUpdatesURL=https://www.haoke.org/software/f2a585b84fbf5b85?platform=windows
VersionInfoVersion=2.16.0.0
VersionInfoCompany=Haoke Tools
VersionInfoProductName=Liquid Wars OS
VersionInfoProductVersion=2.16
VersionInfoDescription=Liquid Wars OS 2.16 Windows x64 Setup
VersionInfoCopyright=Copyright (C) xenris & Haoke Tools (GPL-3.0-or-later)
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19041
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\Liquid Wars OS
DefaultGroupName={cm:AppDisplayName}
DisableProgramGroupPage=yes
AllowNoIcons=yes
UsePreviousAppDir=yes
UsePreviousTasks=yes
CloseApplications=yes
RestartApplications=no
WizardStyle=modern
LanguageDetectionMethod=uilanguage
ShowLanguageDialog=auto
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\液态战争重制版.exe
UninstallDisplayName={cm:AppDisplayName} 2.16
Compression=lzma2/fast
SolidCompression=no
OutputDir={#OutDir}
OutputBaseFilename=液态战争重制版_2.16_Windows_x64_Setup

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
chinesesimplified.AppDisplayName=液态战争重制版
english.AppDisplayName=Liquid Wars OS
chinesesimplified.DesktopIcon=创建桌面快捷方式
english.DesktopIcon=Create a desktop shortcut
chinesesimplified.LaunchApp=立即启动 液态战争重制版
english.LaunchApp=Launch Liquid Wars OS

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "{#StageDir}\液态战争重制版.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\液态战争重制版.pck"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\liquidwars_win64.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\THIRD_PARTY.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\data\*.png"; DestDir: "{app}\data"; Flags: ignoreversion recursesubdirs createallsubdirs nocompression
Source: "{#StageDir}\data\*.ogg"; DestDir: "{app}\data"; Flags: ignoreversion recursesubdirs createallsubdirs nocompression
Source: "{#StageDir}\data\*"; Excludes: "*.png,*.ogg"; DestDir: "{app}\data"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{cm:AppDisplayName}"; Filename: "{app}\液态战争重制版.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\{cm:AppDisplayName}"; Filename: "{app}\液态战争重制版.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\液态战争重制版.exe"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent
