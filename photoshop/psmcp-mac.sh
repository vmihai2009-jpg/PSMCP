#!/bin/zsh
# psmcp-mac.sh - run a PSMCP step in Photoshop on a Mac (no COM there: AppleScript "do javascript").
# Usage: photoshop/psmcp-mac.sh step.jsx
# step.jsx is the BODY of a function: it can use PSMCP.* (psmcp.jsx is loaded first) and should
# `return` what it made (names, bounds). The result comes back as PSMCP's JSON envelope.
here=${0:A:h}; f=${1:A}
tmp=$(mktemp -t psmcp).jsx
{ echo "\$.evalFile(File(\"$here/psmcp.jsx\"));"
  echo 'PSMCP.init(); var R = PSMCP.call(function(){'; cat "$f"; echo '}); R;'; } > "$tmp"
osascript -e "with timeout of 900 seconds" -e "tell application id \"com.adobe.Photoshop\" to do javascript file (POSIX file \"$tmp\")" -e "end timeout"
rm -f "$tmp"
