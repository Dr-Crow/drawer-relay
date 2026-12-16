import re
import xml.etree.ElementTree as ET

def version():
    manifest = ET.parse('AndroidManifest.xml').getroot()
    ver = manifest.get('{http://schemas.android.com/apk/res/android}versionName', '')
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', ver):
        raise ValueError('Expected x.y.z Android versionName')
    return ver

if __name__ == '__main__':
    print(version())
