' probe_replace.vbs <in.ms14> <out.ms14> <cands.txt>
'   each line: placeholder|section|group|family|model
Option Explicit
Dim fso, inPath, outPath, candsPath
Set fso = CreateObject("Scripting.FileSystemObject")
inPath = WScript.Arguments(0)
outPath = WScript.Arguments(1)
candsPath = WScript.Arguments(2)

Dim app, c
Set app = CreateObject("MultisimInterface.MultisimApp")
app.Connect
Set c = app.OpenFile(inPath)
WScript.Echo "opened"

Dim ts, line, f, r
Set ts = fso.OpenTextFile(candsPath, 1)
Do While Not ts.AtEndOfStream
    line = Trim(ts.ReadLine)
    If Len(line) > 0 Then
        f = Split(line, "|")
        On Error Resume Next
        r = c.ReplaceComponent(f(0), f(1), 0, f(2), f(3), f(4), "")
        If Err.Number <> 0 Then
            WScript.Echo f(0) & " <- " & f(2) & "/" & f(3) & "/" & f(4) & " => ERR " & Err.Number & " " & Err.Description
            Err.Clear
        Else
            WScript.Echo f(0) & " <- " & f(2) & "/" & f(3) & "/" & f(4) & " => [" & r & "]"
        End If
        On Error GoTo 0
    End If
Loop
ts.Close
c.SaveAs outPath
WScript.Echo "saved " & outPath
app.Disconnect
WScript.Echo "done"
