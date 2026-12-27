# my own .NET windows (WinForms and WPF); the script loads the layer into itself
param($kind)
Add-Type @'
using System;using System.Runtime.InteropServices;public static class K{[DllImport("kernel32",CharSet=CharSet.Unicode)]public static extern IntPtr LoadLibrary(string s);[DllImport("user32")]public static extern bool SetProcessDpiAwarenessContext(IntPtr p);}
'@
[void][K]::SetProcessDpiAwarenessContext([IntPtr]-4)
if([K]::LoadLibrary('U:\many-hands\layer\hands64.dll') -eq 0){'no layer';exit}
function say($s){[Console]::Out.WriteLine($s);[Console]::Out.Flush()}
if($kind -eq 'forms'){ Add-Type -AssemblyName System.Windows.Forms,System.Drawing
 $f=New-Object Windows.Forms.Form; $f.StartPosition='Manual'; $f.Location='1000,100'; $f.Size='700,500'; $f.TopMost=$true; $f.Text='forms'
 $b=New-Object Windows.Forms.Button; $b.SetBounds(20,40,150,40); $b.Text='Button'; $b.add_Click({say 'button'}); $f.Controls.Add($b)
 $t=New-Object Windows.Forms.TextBox; $t.SetBounds(200,45,300,30); $t.add_TextChanged({say ("text "+$t.Text)}); $f.Controls.Add($t)
 $m=New-Object Windows.Forms.MenuStrip; $i=$m.Items.Add('File'); $x=$i.DropDownItems.Add('Open'); $x.add_Click({say 'menu open'}); $f.Controls.Add($m)
 $d=New-Object Windows.Forms.Button; $d.SetBounds(20,100,150,40); $d.Text='Dialog'; $d.add_Click({say 'dialog'; $r=[Windows.Forms.MessageBox]::Show($f,'hello','q','OKCancel'); say "dialog $r"}); $f.Controls.Add($d)
 $f.add_Shown({say "hwnd $($f.Handle)"}); [Windows.Forms.Application]::Run($f)
} else { Add-Type -AssemblyName PresentationFramework
 [xml]$xa='<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" Title="wpf" Left="1000" Top="100" Width="700" Height="500" Topmost="True" ShowActivated="False"><Canvas><Button Name="b" Canvas.Left="20" Canvas.Top="40" Width="150" Height="40">Button</Button><TextBox Name="t" Canvas.Left="200" Canvas.Top="45" Width="300" Height="30"/><Menu Width="600"><MenuItem Name="i" Header="File"><MenuItem Name="x" Header="Open"/></MenuItem></Menu><Button Name="d" Canvas.Left="20" Canvas.Top="100" Width="150" Height="40">Dialog</Button></Canvas></Window>'
 $w=[Windows.Markup.XamlReader]::Load((New-Object Xml.XmlNodeReader $xa)); $w.FindName('b').add_Click({say 'button'}); $t=$w.FindName('t'); $t.add_TextChanged({say ("text "+$t.Text)}); $w.FindName('x').add_Click({say 'menu open'}); $w.FindName('d').add_Click({say 'dialog'; $r=[Windows.MessageBox]::Show($w,'hello','q','OKCancel'); say "dialog $r"})
 $w.add_ContentRendered({say "hwnd $((New-Object Windows.Interop.WindowInteropHelper $w).Handle)"}); [void]$w.ShowDialog() }
