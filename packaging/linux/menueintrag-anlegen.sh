#!/bin/sh
# Legt einen Eintrag im Anwendungsmenü an (für die aktuelle Benutzerin / den aktuellen Benutzer).
# Creates an entry in the application menu for the current user.
DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/berea.desktop" <<EOT
[Desktop Entry]
Type=Application
Name=Berea
GenericName=Bibelstellen für OpenLP
Comment=Erkennt Bibelstellen in der Predigt und zeigt sie in OpenLP
Exec="$DIR/Berea"
Icon=$DIR/icon.png
Terminal=false
Categories=AudioVideo;Office;
EOT
echo "Menüeintrag angelegt / menu entry created."
