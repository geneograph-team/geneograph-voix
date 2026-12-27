; Inno Setup: one installer with the app and the speech model. Run through build.py, which passes the values.
[Setup]
AppId={{6E0B8C6B-6A0F-4B55-9B0B-2C1E5E7F8D31}
AppName=GeneoGraph VoIx
AppVersion={#Version}
AppVerName=GeneoGraph VoIx {#Version}
AppPublisher=GeneoGraph
AppPublisherURL=https://github.com/geneograph-team/geneograph-voix
VersionInfoVersion={#Version}
; For the current user only, so no administrator is needed.
PrivilegesRequired=lowest
DefaultDirName={autopf}\GeneoGraph VoIx
DisableProgramGroupPage=yes
DisableDirPage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
LicenseFile={#Root}\LICENSE.txt
SetupIconFile={#Root}\src\voix\assets\app.ico
UninstallDisplayIcon={app}\VoIx.exe
UninstallDisplayName=GeneoGraph VoIx
WizardStyle=modern
; Makes Windows show the icon of this version on existing shortcuts.
ChangesAssociations=yes
CloseApplications=yes
RestartApplications=no
Compression=lzma2/normal
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=6
SolidCompression=no
OutputDir={#Output}
OutputBaseFilename=GeneoGraph-VoIx-{#Version}-setup

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "uk"; MessagesFile: "compiler:Languages\Ukrainian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[InstallDelete]
; Files of the previous version. Records are kept elsewhere and are not touched.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#App}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "{#Notices}\*"; DestDir: "{app}\licenses"; Flags: recursesubdirs ignoreversion
#define Model(str Name) 'Source: "' + Models + '\' + Name + '"; DestDir: "{app}\models\' + ExtractFileDir(Name) + '"; Flags: ignoreversion'
{#Model("gigaam-v4\v4_rnnt_encoder.int8.onnx")}
{#Model("gigaam-v4\v4_rnnt_encoder.fp16.onnx")}
{#Model("gigaam-v4\v4_rnnt_decoder.int8.onnx")}
{#Model("gigaam-v4\v4_rnnt_joint.int8.onnx")}
{#Model("gigaam-v4\v4_rnnt_vocab.txt")}
{#Model("gigaam-v4\config.json")}
{#Model("gigaam-v4\LICENSE.txt")}
{#Model("silero-vad\silero_vad.onnx")}
{#Model("silero-vad\LICENSE.txt")}

[Icons]
Name: "{autoprograms}\GeneoGraph VoIx"; Filename: "{app}\VoIx.exe"
Name: "{autodesktop}\GeneoGraph VoIx"; Filename: "{app}\VoIx.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VoIx.exe"; Description: "{cm:LaunchProgram,GeneoGraph VoIx}"; Flags: nowait postinstall skipifsilent
