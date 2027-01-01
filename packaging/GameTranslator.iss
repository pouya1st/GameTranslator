#ifndef AppVersion
  #define AppVersion "0.3.0"
#endif
[Setup]
AppId={{2CBE06CF-A930-47B3-882C-9A61B7A8D4B0}
AppName=GameTranslator
AppVersion={#AppVersion}
AppPublisher=GameTranslator contributors
DefaultDirName={localappdata}\Programs\GameTranslator
DefaultGroupName=GameTranslator
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\outputs
OutputBaseFilename=GameTranslator-{#AppVersion}-Windows-x64-Setup
Compression=lzma2/normal
SolidCompression=yes
UninstallDisplayIcon={app}\GameTranslator.exe

[Files]
Source: "..\work\frozen\GameTranslator\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\GameTranslator"; Filename: "{app}\GameTranslator.exe"
Name: "{group}\Uninstall GameTranslator"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\GameTranslator.exe"; Description: "Launch GameTranslator"; Flags: nowait postinstall skipifsilent
