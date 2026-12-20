#ifndef MyVersion
  #define MyVersion "1.0.0"
#endif
[Setup]
AppId={{8D3F6A52-1B7E-4C90-A3D4-5E2F9B6C1A70}
AppName=Raphplay
AppVersion={#MyVersion}
AppPublisher=RapHuhn2000
AppCopyright=Copyright (C) 2026 RapHuhn2000
VersionInfoCompany=RapHuhn2000
VersionInfoCopyright=Copyright (C) 2026 RapHuhn2000
VersionInfoDescription=Raphplay Setup
VersionInfoVersion={#MyVersion}
LicenseFile=LICENSE
DefaultDirName={autopf}\Raphplay
DefaultGroupName=Raphplay
UninstallDisplayIcon={app}\Raphplay.exe
SetupIconFile=icon.ico
OutputDir=dist-installer
OutputBaseFilename=Raphplay-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes
ChangesAssociations=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "dutch"; MessagesFile: "compiler:Languages\Dutch.isl"
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"

[CustomMessages]
english.AssocFiles=Use Raphplay as the default player for video and audio files
german.AssocFiles=Raphplay als Standard-Player für Video- und Audiodateien verwenden
french.AssocFiles=Utiliser Raphplay comme lecteur par défaut pour les vidéos et l'audio
spanish.AssocFiles=Usar Raphplay como reproductor predeterminado de vídeo y audio
italian.AssocFiles=Usa Raphplay come lettore predefinito per video e audio
brazilianportuguese.AssocFiles=Usar o Raphplay como player padrão de vídeo e áudio
dutch.AssocFiles=Raphplay gebruiken als standaardspeler voor video en audio
polish.AssocFiles=Użyj Raphplay jako domyślnego odtwarzacza wideo i audio
russian.AssocFiles=Использовать Raphplay как проигрыватель видео и аудио по умолчанию
turkish.AssocFiles=Video ve ses dosyaları için varsayılan oynatıcı olarak Raphplay kullan
japanese.AssocFiles=動画と音声ファイルの既定のプレーヤーとして Raphplay を使う

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "assoc"; Description: "{cm:AssocFiles}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist-app\Raphplay\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "THIRD_PARTY.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Raphplay"; Filename: "{app}\Raphplay.exe"
Name: "{group}\{cm:UninstallProgram,Raphplay}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Raphplay"; Filename: "{app}\Raphplay.exe"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\Raphplay.Media"; ValueType: string; ValueName: ""; ValueData: "Raphplay media file"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Raphplay.Media\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\Raphplay.exe,0"
Root: HKA; Subkey: "Software\Classes\Raphplay.Media\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Raphplay.exe"" ""%1"""
Root: HKA; Subkey: "Software\Raphplay\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "Raphplay"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Raphplay\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Raphplay media player"
Root: HKA; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "Raphplay"; ValueData: "Software\Raphplay\Capabilities"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mp4"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mp4\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mkv"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mkv\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".avi"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.avi\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mov"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mov\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".webm"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.webm\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".wmv"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.wmv\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".flv"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.flv\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".m4v"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.m4v\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".ts"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.ts\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mts"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mts\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".m2ts"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.m2ts\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mpg"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mpg\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mpeg"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mpeg\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".3gp"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.3gp\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".ogv"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.ogv\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".vob"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.vob\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".divx"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.divx\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".asf"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.asf\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".rm"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.rm\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".rmvb"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.rmvb\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mp3"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mp3\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".flac"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.flac\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".wav"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.wav\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".ogg"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.ogg\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".oga"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.oga\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".m4a"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.m4a\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".aac"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.aac\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".opus"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.opus\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".wma"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.wma\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".aiff"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.aiff\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".aif"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.aif\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".ape"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.ape\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mka"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mka\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".amr"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.amr\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".mid"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.mid\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".midi"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.midi\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".m3u"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.m3u\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".m3u8"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.m3u8\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Raphplay\Capabilities\FileAssociations"; ValueType: string; ValueName: ".pls"; ValueData: "Raphplay.Media"
Root: HKA; Subkey: "Software\Classes\.pls\OpenWithProgids"; ValueType: string; ValueName: "Raphplay.Media"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc

[Run]
Filename: "{app}\Raphplay.exe"; Description: "{cm:LaunchProgram,Raphplay}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Raphplay.exe"; Flags: nowait; Check: WizardSilent
