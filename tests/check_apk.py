"""Check built resources, privacy constraints and archive layout. No device required."""
import re
import subprocess
import sys
import zipfile

tool, apk = sys.argv[1:]

def dump(kind, *rest):
    return subprocess.check_output([tool, 'dump', kind, apk, *rest], text=True)

with zipfile.ZipFile(apk) as z:
    assert z.testzip() is None
    assert not any(n.endswith(('.p12', '.keystore', '.jks', '.so')) for n in z.namelist())
    assert [n for n in z.namelist() if n.endswith('.dex')] == ['classes.dex']
    data = z.read('classes.dex')
    for token in (b'android.intent.action.ALL_APPS', b'launcher.intent_action_all_apps_toggle',
                  b'com.google.android.apps.nexuslauncher', b'googleapp://lens', b'google://lens',
                  b'com.google.ar.lens', b'com.google.android.googlequicksearchbox'):
        assert token in data, token
m = dump('xmltree','--file','AndroidManifest.xml')
assert 'uses-permission' not in m and 'android.intent.category.HOME' in m.split('E: queries (')[1].split('E: application (')[0]
assert 'android.intent.category.HOME' not in m.split('E: application (')[1]
assert m.count('E: activity (') == 2 and m.count('E: receiver (') == 1
activities = [block.split('E: ', 1)[0] for block in m.split('E: activity (')[1:]]
lens, = (block for block in activities if '".LensActivity"' in block)
assert re.search(r'exported\(.*?\)=(?:false|0x00000000)', lens), lens
assert re.search(r'excludeFromRecents\(.*?\)=(?:true|0xffffffff)', lens), lens
assert 'noHistory(' not in lens and 'launchMode(' not in lens
assert b'startActivityForResult' in data and b'onActivityResult' in data
assert m.count('E: service (') == 1 and 'android.appwidget.provider' in m
assert 'com.google.android.apps.nexuslauncher' in m and 'android.intent.action.WEB_SEARCH' not in m
assert 'android.permission.BIND_ACCESSIBILITY_SERVICE' in m
assert 'uses-permission' not in dump('permissions')
x = dump('xmltree','--file','res/xml/focus.xml')
assert 'accessibilityEventTypes' not in x
for cap in ('canPerformGestures','canRequestFilterKeyEvents','canTakeScreenshot','canRetrieveWindowContent','isAccessibilityTool'):
    assert re.search(cap+r'\(.*?\)=(?:false|0x00000000)',x), x
for forbidden in (b'getRootInActiveWindow', b'dispatchGesture', b'getWindows', b'getSource', b'takeScreenshot', b'getText', b'getEventType'):
    assert forbidden not in data, forbidden
assert b'performGlobalAction' in data and b'getSystemActions' in data
w = dump('xmltree','--file','res/xml/drawer.xml')
# Launcher3 QsbContainerView excludes configurable providers from its search picker.
# This checks the compiled candidate. OEM selection and host binding need a device.
assert 'package="local.drawerrelay"' in m
receiver = m.split('E: receiver (', 1)[1]
assert '".DrawerWidget"' in receiver and 'android.appwidget.action.APPWIDGET_UPDATE' in receiver
meta = receiver.split('"android.appwidget.provider"', 1)[1]
resource_id = re.search(r':resource\([^)]*\)=@(0x[0-9a-f]+)', meta).group(1)
resources = dump('resources')
assert re.search(r'resource ' + resource_id + r' xml/drawer\b', resources)
with zipfile.ZipFile(apk) as z:
    assert [n for n in z.namelist() if re.fullmatch(r'res/xml[^/]*/drawer\.xml', n)] == ['res/xml/drawer.xml']
assert ':configure(' not in w, 'The search bar provider must render with no configuration activity'
assert 'E: appwidget-provider' in w
initial = re.search(r':initialLayout\([^)]*\)=@(0x[0-9a-f]+)', w).group(1)
assert re.search(r'resource ' + initial + r' layout/bar_drawer\b', resources)
print('PASS packaged search provider, no configuration activity and matching initial layout')

assert re.search(r'widgetCategory\(.*?\)=0x00000005',w)
assert re.search(r'targetCellWidth\(.*?\)=(?:5|0x00000005)\b',w), w
assert re.search(r'targetCellHeight\(.*?\)=(?:1|0x00000001)\b',w), w
assert b'android.speech.action.WEB_SEARCH' in data and b'android.speech.extra.WEB_SEARCH_ONLY' in data
assert 'previewLayout' in w and 'initialLayout' in w
bar = dump('xmltree','--file','res/layout/bar.xml')
assert set(re.findall(r'E: (\w+) ',bar)) == {'FrameLayout','LinearLayout','TextView','ImageView'}
assert bar.count('clickable(')==3 and bar.count('contentDescription')==3
assert 'android.intent.action.VIEW' not in m and m.count('E: package (') == 3
print('PASS APK integrity, widget metadata, supported RemoteViews classes, no requested permissions or screen access, no search interception or Home registration')

p = dump('xmltree','--file','res/layout/bar_pixel.xml')
assert set(re.findall(r'E: (\w+) ',p)) == {'FrameLayout','LinearLayout','TextView','ImageView'}
assert p.count('clickable(')==3 and p.count('contentDescription')==3
assert '52.000000dp' in p and '28.000000dp' in p and '48.000000dp' in p
assert '48.000000dp' in bar and '52.000000dp' not in bar
assert b'pixelStyle' in data and b'fullWidth' in data
import xml.etree.ElementTree as ET
tree=ET.parse('res/drawable/gradient_g.xml')
offsets=[float(n.attrib['{http://schemas.android.com/apk/res/android}offset']) for n in tree.iter('item')]
assert len(offsets)>8 and offsets==sorted(offsets) and offsets[0]==0 and offsets[-1]==1
print('PASS Pixel and classic layouts, control targets and gradient')

d = dump('xmltree','--file','res/layout/bar_drawer.xml')
assert d.count('clickable(')==3 and '52.000000dp' in d and '24.000000dp' in d
assert b'com.google.android.googlequicksearchbox.action.CLASSIC_GSA_VOICE_SEARCH' in data
assert b'com.google.android.googlequicksearchbox.category.SEARCH_WIDGET' in data
assert b'android.speech.extra.LANGUAGE_MODEL' in data and b'web_search' in data
assert 'CheckedTextView' in dump('xmltree','--file','res/layout/choice.xml')
from pathlib import Path
android = '{http://schemas.android.com/apk/res/android}'
ids = lambda n: {a.get(android+'id','').split('/')[-1] for a in ET.parse('res/layout/'+n+'.xml').iter()}
main_ids = ids('main')
assert {'shortcutHelp','shortcutStatus','iconChoice','styleChoice','styleChoiceGlyph','iconChoiceGlyph','widthRow','previewBox'} <= main_ids
source=Path('src/local/drawerrelay/MainActivity.java').read_text()
assert set(re.findall(r'R\.id\.(\w+)',source)) <= main_ids|ids('bar_drawer')|ids('dock_guide')
for name in ('bar_drawer','bar_pixel','bar'):
    assert {'lead','mic','lens','hint','tap','backdrop'} <= ids(name)
for variant in ('values','values-night'):
    resources=ET.parse('res/'+variant+'/colors.xml')
    assert all(resources.find("color[@name='"+name+"']").text.startswith('@android:color/system_') for name in ('accent','page','text','muted','panel'))
print('PASS voice intent fields, drawer layout, picker and day/night system palette')

sample=Path('src/local/drawerrelay/StyleSamples.java').read_text()
assert "Bar.layoutFor(style)" in sample and "Bar.insetFor(style, fullWidth, density)" in sample
assert all(key in sample for key in ('R.id.mic','R.id.lens','part.setClickable(false)','part.setFocusable(false)','part.setVisibility(View.VISIBLE)'))
assert 'startActivity' not in sample and 'PendingIntent' not in sample
assert sample.count('putInt(')==1 and 'putInt("appearance", which)' in sample
assert {'sampleBox','sampleName'} <= ids('style_sample')
assert 'CheckedTextView' in dump('xmltree','--file','res/layout/style_sample.xml')
for name in ('bar_drawer','bar_pixel','bar'):
    root = ET.parse('res/layout/'+name+'.xml')
    for key in ('lead','mic','lens'):
        icon = next(el for el in root.iter() if el.get(android+'id','').endswith('/'+key))
        assert icon.get(android+'src','').startswith('@drawable/')
print('PASS all three picker sample layouts, full icon sets, non-interactive icons and isolated style choice')

strings=Path('res/values/strings.xml').read_text()
assert not any(x in strings for x in ('Lens link A','Lens link B','Use full width'))
assert 'Side margins' in strings and 'Shortcut help' in strings
assert all('frame' in ids(k) for k in ('bar','bar_pixel','bar_drawer'))
print('PASS simple shortcut labels and shared frame ID')

guide = Path('src/local/drawerrelay/SetupGuide.java').read_text()
assert set(re.findall(r'R\.id\.(\w+)',guide)) <= ids('guide')|main_ids
assert {'dockIntro','dockSetup'} <= ids('dock_guide')
assert 'dockGuide' in ids('guide')
xml = ET.parse('res/layout/dock_guide.xml')
assert [el.get(android+'text') for el in xml.iter('TextView') if el.get('style')=='@style/Command'] == [
    '@string/adb_'+key for key in ('checks','enable','restore','unset','google')]
assert {'guideStatus','guideBody','guideTitle','primary','previous','skip','secondary','art'} <= ids('guide')
for kind in ('apps','keys','place'):
    assert 'E: vector' in dump('xmltree','--file','res/drawable/guide_'+kind+'.xml')
print('PASS setup control references and compiled illustrations')
