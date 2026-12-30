#!/usr/bin/python3
import os,sys,json,time,threading,subprocess,stat,mimetypes,shutil,configparser,re,errno,selectors,copy,math,ctypes,tempfile,hashlib,secrets
from urllib.parse import unquote
try:
    from gi.repository import Gio, GLib
except ImportError:
    Gio=None
from pathlib import Path
from functools import lru_cache
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from PySide6.QtSvg import QSvgRenderer
H=str(Path.home())
PC='This PC'
TRASH='Recycle Bin'
cfg=Path(os.environ.get('XDG_CONFIG_HOME',H+'/.config'))/'cappy-preview'/'preferences.json'
places=['Desktop','Documents','Downloads','Pictures','Music','Videos']
def user_locations():
    result={name:Path(H)/name for name in places}
    try:
        cfg_path=Path(os.environ.get('XDG_CONFIG_HOME',H+'/.config'))/'user-dirs.dirs'
        for line in cfg_path.read_text().splitlines():
            match=re.fullmatch(r'XDG_([A-Z]+)_DIR="(.*)"',line.strip())
            if match:
                key={'DESKTOP':'Desktop','DOCUMENTS':'Documents','DOWNLOAD':'Downloads','PICTURES':'Pictures','MUSIC':'Music','VIDEOS':'Videos'}.get(match[1])
                if key:
                    value=match[2].replace('$HOME',H).replace(r'\"','"')
                    if os.path.isabs(value):result[key]=Path(value)
    except OSError:pass
    return [H]+list(dict.fromkeys(str(path) for path in result.values() if path.is_dir() and str(path)!=H))
initial=user_locations()
try: prefs=json.loads(cfg.read_text())
except (OSError,ValueError): prefs={}
if not isinstance(prefs,dict):prefs={}
def save():
    try:
        cfg.parent.mkdir(parents=True,exist_ok=True)
        tmp=cfg.with_suffix('.'+str(os.getpid()))
        tmp.write_text(json.dumps(prefs,indent=2));tmp.replace(cfg)
    except OSError as e: print(e,file=sys.stderr)
def title(p):return 'Home' if p==H else os.path.basename(p) or 'File system'
def size(n):
    for unit in ['B','KB','MB','GB','TB','PB']:
        if n<1024:return f'{n:.0f} B' if unit=='B' else f'{n:.1f} {unit}'
        n/=1024
    return '—'
paths={
'lock':'M5 11h14v10H5zM8 11V7a4 4 0 1 1 8 0v4M12 15v3','mount':'M4 15h16v5H4zM12 3v10M7 8l5 5 5-5','close':'M6 6l12 12M6 18L18 6','min':'M5 12h14','max':'M5 5h14v14H5z','restore':'M8 5h11v11M5 8h11v11H5z','calc':'M5 2h14v20H5zM8 6h8v4H8zM8 14h2M14 14h2M8 18h2M14 18h2','settings':'M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M5 19l3-3M16 8l3-3M18 12a6 6 0 1 1-12 0 6 6 0 1 1 12 0',
'back':'M20 12H4M11 5l-7 7 7 7','next':'M4 12h16M13 5l7 7-7 7','up':'M12 20V4M5 11l7-7 7 7',
'reload':'M20 10a8 8 0 1 0 0 5M20 4v6h-6','arrow':'M9 6l6 6-6 6','down':'M6 9l6 6 6-6',
'search':'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6',
'plus':'M12 4v16M4 12h16','side':'M3 4h18v16H3zM9 4v16',
'Home':'M3 10l9-7 9 7v10h-6v-7H9v7H3z',
PC:'M2 4h20v13H2zM12 17v4M7 21h10',
'Desktop':'M3 4h18v13H3zM1 20h22','Documents':'M5 2h9l5 5v15H5zM14 2v6h5M9 12h6M9 16h6',
'Downloads':'M12 2v13M6 9l6 6 6-6M4 16v5h16v-5',
'Pictures':'M3 4h18v16H3zM3 17l6-6 5 5 3-3 4 4M15 8h1v1h-1z',
'Music':'M10 17a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0V5l11-2v12a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0M10 9l11-2',
'Videos':'M2 5h13v14H2zM15 10l6-4v12l-6-4',
'trash':'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7',
'grid':'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
'list':'M3 5h2M9 5h12M3 12h2M9 12h12M3 19h2M9 19h12',
'more':'M4 12h.1M12 12h.1M20 12h.1','scan':'M10 3a9 9 0 1 0 11 11H10zM14 2v8h8a9 9 0 0 0-8-8z',
'sort':'M3 6h11M3 12h8M3 18h5M18 4v16M14 16l4 4 4-4',
'copy':'M8 8h12v13H8zM5 16H3V3h12v2','cut':'M9 15L20 3M4 3l11 12M10 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M20 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
'paste':'M8 5H4v16h16V5h-4M8 3h8v4H8zM8 12h8M8 16h6',
'folder':'M2 5h8l2 2h10v13H2z','disk':'M3 14l3-9h12l3 9v5H3zM3 14h18M17 16.5h1'}
accent='#80baff'
THEMES={
 'Midnight':('#1b1e23','#171a1e','#1b1e23','#171a1e','#2b3038','#23272e','#353b44','#304865','#edf1fa','#a9b2bf','#8bbcff'),
 'Graphite':('#202020','#171717','#272727','#252525','#343434','#2b2b2b','#414141','#325675','#f3f3f3','#bfbfbf','#86caff'),
 'Daylight':('#f9fafc','#e5ebf3','#f1f5fa','#f5f7fa','#ffffff','#ffffff','#d7e0eb','#dceafb','#242b38','#526174','#1768b5'),
 'Latte':('#faf5ec','#e8ddce','#f3eadd','#f7efe4','#fffaf3','#fffaf4','#ded0bc','#ecdac0','#402f24','#77604e','#99601f'),
 'Forest':('#172522','#10201d','#1d302b','#1b2b27','#304a42','#253a34','#38564c','#2e5549','#e8f5ed','#b0ccbd','#81dab3'),
 'Liquid Glass':('#151618','#151618','#1e2023','#151618','#383b40','#26282b','#42454a','#394e68','#f5f6f8','#c0c4ca','#a3cbff'),
 'Violet':('#201d2e','#151321','#29243a','#252133','#3c3353','#302941','#443b57','#51436f','#f1edff','#c1b6df','#c1a6ff')
}
theme_name=prefs.get('theme','Midnight')
theme_colors=THEMES.get(theme_name,THEMES['Midnight'])
SYSTEM_ICON_THEME=''
# Persist each theme's own appearance profile, independently of active previews.
APPEARANCE_DRAFT=None
SURFACES={
    'main':('Main window',65,'#151618'),
    'title':('Tab bar',72,'#151618'),
    'navigation':('Address toolbar',69,'#151618'),
    'commands':('Command bar',69,'#151618'),
    'sidebar':('Sidebar',72,'#151618'),
    'status':('Status bar',65,'#151618'),
    'menu':('Menus & dropdowns',82,'#202225'),
    'dialog':('Dialogs & settings',84,'#1b1d20'),
}
COMPONENTS={
    'field':('Address & input fields',18,'#000000'),
    'card':('Cards & settings groups',6,'#ffffff'),
    'tab':('Selected tabs',13,'#ffffff'),
    'selection':('Selected files & shortcuts',32,'#8cbaff'),
    'hover':('Hover highlight',9,'#ffffff'),
}
def appearance_value(key,default=None):
    return (APPEARANCE_DRAFT if APPEARANCE_DRAFT is not None else prefs).get(key,default)
def bounded(value,default,lo,hi):
    try:
        val=float(value)
        return max(lo,min(hi,val)) if math.isfinite(val) else default
    except (ValueError,TypeError):return default
def valid_color(value,default):
    return value.lower() if isinstance(value,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',value) else default
def profile_defaults(key,legacy=False):
    materials={}
    old=bounded(prefs.get('glassOpacity',65),65,0,100) if legacy and key=='Liquid Glass' else 65
    for name,(_,opacity,tint) in {**SURFACES,**COMPONENTS}.items():
        if name in ('main','title','navigation','commands','sidebar','status'):opacity=bounded(old+opacity-65,opacity,0,100)
        materials[name]={'opacity':opacity,'tint':tint}
    return {'materials':materials,'accent':'','windowRadius':12,'controlRadius':8,'rim':13,'blur':True,'popupBlur':True,'rowHeight':36,'sideRowHeight':40,'iconSize':22,'fontSize':14}
# Curated, complete profiles. Their values are independent of the user's advanced edits.
SOLID_PRESETS={
    'balanced':('Balanced','The original theme with comfortable everyday spacing.'),
    'compact':('Compact','More files on screen, smaller icons and tighter controls.'),
    'spacious':('Spacious','Larger text, icons and rows with more breathing room.'),
    'rounded':('Soft corners','A softer, more rounded look with comfortable spacing.'),
}
GLASS_PRESETS={
    'balanced':('Balanced','A clear glass finish with readable menus and controls.'),
    'clear':('Clear glass','More desktop shows through, with denser floating menus.'),
    'frosted':('Frosted glass','A denser translucent finish for easier reading.'),
    'opaque':('Solid glass','The glass styling with opaque window surfaces and blur off.'),
}
def preset_choices(key):
    return GLASS_PRESETS if key=='Liquid Glass' else SOLID_PRESETS
def preset_profile(key,preset):
    d=profile_defaults(key)
    if preset not in preset_choices(key):preset='balanced'
    if preset=='compact':
        d.update(rowHeight=30,sideRowHeight=32,iconSize=19,fontSize=13,controlRadius=5,windowRadius=8)
    elif preset=='spacious':
        d.update(rowHeight=46,sideRowHeight=50,iconSize=28,fontSize=15,controlRadius=10,windowRadius=14)
    elif preset=='rounded':
        d.update(rowHeight=40,sideRowHeight=44,iconSize=24,controlRadius=14,windowRadius=20)
    elif preset in ('clear','frosted','opaque'):
        density={
            'clear':{'main':43,'title':49,'navigation':47,'commands':47,'sidebar':50,'status':43,'menu':70,'dialog':76,'field':13,'card':5,'tab':16,'selection':36,'hover':11},
            'frosted':{'main':83,'title':88,'navigation':86,'commands':86,'sidebar':89,'status':83,'menu':93,'dialog':95,'field':18,'card':7,'tab':14,'selection':32,'hover':9},
            'opaque':{name:100 for name in SURFACES}
        }[preset]
        for name,value in density.items():d['materials'][name]['opacity']=value
        if preset=='clear':d.update(rim=17,windowRadius=14,controlRadius=9)
        elif preset=='frosted':d.update(rim=11,windowRadius=15,controlRadius=10)
        else:d.update(blur=False,popupBlur=False,rim=10)
    return d
def match_preset(key,profile):
    for name in preset_choices(key):
        if profile==preset_profile(key,name):return name
    return 'custom'
def normalize_profile(key,raw=None,legacy=True):
    d=profile_defaults(key,legacy);raw=raw if isinstance(raw,dict) else {}
    src=raw.get('materials',{});src=src if isinstance(src,dict) else {}
    for name,entry in d['materials'].items():
        old=src.get(name,{});old=old if isinstance(old,dict) else {}
        entry['opacity']=bounded(old.get('opacity'),entry['opacity'],0,100)
        entry['tint']=valid_color(old.get('tint'),entry['tint'])
    for name,lo,hi in [('windowRadius',0,24),('controlRadius',0,18),('rim',0,100),('rowHeight',28,58),('sideRowHeight',28,58),('iconSize',16,36),('fontSize',12,17)]:
        d[name]=int(round(bounded(raw.get(name),d[name],lo,hi)))
    for name in ('blur','popupBlur'):
        if isinstance(raw.get(name),bool):d[name]=raw[name]
    d['accent']=valid_color(raw.get('accent'),'')
    return d
def appearance_profile(key=None):
    key=key or appearance_value('theme','Midnight')
    profiles=appearance_value('appearanceProfiles',{})
    raw=profiles.get(key) if isinstance(profiles,dict) else None
    return normalize_profile(key,raw)
def glass_opacity():return appearance_profile()['materials']['main']['opacity']
def material_color(name,profile=None):
    data=(profile or appearance_profile())['materials'][name];c=QColor(data['tint']);c.setAlpha(round(255*data['opacity']/100));return c
def rgba(color):
    c=QColor(color);return f'rgba({c.red()},{c.green()},{c.blue()},{c.alpha()})'
def contrast_ratio(a,b):
    def lum(c):
        rgb=[c.redF(),c.greenF(),c.blueF()]
        linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
        return .2126*linear[0]+.7152*linear[1]+.0722*linear[2]
    x,y=lum(QColor(a)),lum(QColor(b));return (max(x,y)+.05)/(min(x,y)+.05)
def surface_ink(surface='main',muted=False):
    if theme_name!='Liquid Glass':return theme_colors[9 if muted else 8]
    tint=material_color(surface);fg='#f5f6f8' if contrast_ratio(tint,'#f5f6f8')>=contrast_ratio(tint,'#16181b') else '#16181b'
    return ('#c0c4ca' if fg=='#f5f6f8' else '#454951') if muted and contrast_ratio(tint,'#c0c4ca' if fg=='#f5f6f8' else '#454951')>=4.5 else fg
def tinted_surface(surface,component=None):
    if theme_name!='Liquid Glass':
        return QColor(theme_colors[{'title':1,'navigation':2,'commands':3,'sidebar':3,'menu':5,'dialog':0}.get(surface,0)])
    bg=material_color(surface)
    if component:
        overlay=material_color(component);t=overlay.alphaF()
        return QColor(round(bg.red()*(1-t)+overlay.red()*t),round(bg.green()*(1-t)+overlay.green()*t),round(bg.blue()*(1-t)+overlay.blue()*t))
    return bg
def component_ink(surface,component):
    if theme_name!='Liquid Glass':return theme_colors[8]
    tint=tinted_surface(surface,component)
    return '#f5f6f8' if contrast_ratio(tint,'#f5f6f8')>=contrast_ratio(tint,'#16181b') else '#16181b'
def surface_accent(surface='main',component=None):
    tint=tinted_surface(surface,component);color=theme_colors[10]
    return color if contrast_ratio(tint,color)>=3 else component_ink(surface,component) if component else surface_ink(surface)

SURFACE_WIDGETS={'tabs':'title','nav':'navigation','tools':'commands','side':'sidebar','statusbar':'status'}
def widget_surface(widget):
    w=widget
    while w is not None:
        if w.objectName() in SURFACE_WIDGETS:return SURFACE_WIDGETS[w.objectName()]
        if isinstance(w,QMenu):return 'menu'
        if isinstance(w,QDialog):return 'dialog'
        w=w.parentWidget()
    return 'main'
@lru_cache(maxsize=1)
def compositor_bridge():
    if QApplication.instance().platformName() not in ('xcb','wayland','wayland-egl'):return None
    try:
        import ctypes
        import shiboken6
        lib=ctypes.CDLL(str(Path(__file__).with_name('libcappy-glass.so')))
        func=lib.cappy_blur
        func.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int]
        func.restype=ctypes.c_int
        return func,shiboken6.getCppPointer
    except (ImportError,OSError,AttributeError):return None

def sync_blur(widget,enabled,radius,previous=False):
    try:
        bridge=compositor_bridge();window=widget.windowHandle()
        if bridge and window and widget.isVisible() and (enabled or previous):
            return bool(bridge[0](bridge[1](window)[0],int(enabled),widget.width(),widget.height(),int(radius))) and enabled
    except (RuntimeError,TypeError,ValueError):pass
    return False

class PopupMaterials(QObject):
    """Give app-owned native popup surfaces an alpha channel before their first show."""
    @staticmethod
    def kind(w):
        if isinstance(w,QMenu):return 'menu'
        if isinstance(w,QDialog):return 'dialog'
        if isinstance(w,QWidget) and w.isWindow() and w.metaObject().className() in ('QComboBoxPrivateContainer','QTipLabel'):return 'menu'
        return None
    def configure(self,w):
        try:
            if not w.property('cappyMaterial'):
                w.setProperty('cappyMaterial',True)
                w.setAttribute(Qt.WA_TranslucentBackground,True)
                if not isinstance(w,QMenu):w.setAttribute(Qt.WA_StyledBackground,True)
            self.recolor(w)
        except RuntimeError:pass
    def recolor(self,w):
        kind=self.kind(w)
        if not kind:return
        if theme_name=='Liquid Glass':
            pal=QPalette(QApplication.instance().palette())
            for role in (QPalette.WindowText,QPalette.Text,QPalette.ButtonText):pal.setColor(role,QColor(surface_ink(kind)))
            for role in (QPalette.Window,QPalette.Base,QPalette.AlternateBase):pal.setColor(role,QColor(0,0,0,0))
            w.setPalette(pal)
        else:w.setPalette(QApplication.instance().palette())
    def update_window(self,w):
        try:
            if not w.isVisible():return
            profile=appearance_profile();enabled=theme_name=='Liquid Glass' and profile['popupBlur']
            radius=profile['windowRadius'] if self.kind(w)=='dialog' else min(16,profile['controlRadius']+3)
            before=bool(w.property('cappyBlur'))
            w.setProperty('cappyBlur',sync_blur(w,enabled,radius,before))
        except RuntimeError:pass
    def eventFilter(self,obj,event):
        if not isinstance(obj,QWidget):return False
        kind=self.kind(obj)
        if kind:
            if event.type()==QEvent.Polish:self.configure(obj)
            elif event.type()==QEvent.Paint and (kind=='dialog' or obj.metaObject().className()=='QComboBoxPrivateContainer') and obj.property('cappyMaterial'):
                # Qt skips its standard dialog background on the transparent surface.
                # Paint the single material directly, using source alpha instead of layering.
                profile=appearance_profile();radius=profile['windowRadius'] if kind=='dialog' else min(16,profile['controlRadius']+3)
                painter=QPainter(obj);painter.setRenderHint(QPainter.Antialiasing)
                painter.setCompositionMode(QPainter.CompositionMode_Source);painter.fillRect(obj.rect(),Qt.transparent)
                fill=material_color(kind,profile) if theme_name=='Liquid Glass' else QColor(theme_colors[0])
                painter.setBrush(fill);painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(QRectF(obj.rect()),radius,radius)
                rim=QColor(surface_ink(kind));rim.setAlpha(round(profile['rim']*2.55) if theme_name=='Liquid Glass' else 32)
                painter.setCompositionMode(QPainter.CompositionMode_SourceOver);painter.setBrush(Qt.NoBrush);painter.setPen(QPen(rim,1))
                painter.drawRoundedRect(QRectF(obj.rect()).adjusted(.5,.5,-.5,-.5),radius,radius)
                painter.end()
            elif event.type()==QEvent.Show:
                if not obj.property('cappyMaterial'):self.configure(obj)
                QTimer.singleShot(0,lambda w=obj:self.update_window(w))
            elif event.type()==QEvent.Resize and obj.isVisible():
                QTimer.singleShot(0,lambda w=obj:self.update_window(w))
        return False
    def refresh(self):
        for w in QApplication.topLevelWidgets():
            if self.kind(w):
                self.configure(w);w.update()
                if w.isVisible():self.update_window(w)

def mime_handlers(path):
    """Resolve MIME aliases before dispatch; never execute a file by extension."""
    if not Gio:return None,None,[]
    guessed=Gio.content_type_guess(path,None)[0]
    if path.lower().endswith('.appimage'):
        types=list(dict.fromkeys(['application/vnd.appimage','application/x-iso9660-appimage','application/x-appimage',guessed]))
        # Generic binary/executable defaults must not accidentally run AppImages.
        types=[t for t in types if 'appimage' in t]
    else:types=[guessed]
    default=None;kind=types[0];apps=[];seen=set()
    for t in types:
        found=Gio.AppInfo.get_default_for_type(t,False)
        if default is None and found is not None:default=found;kind=t
        for candidate in Gio.AppInfo.get_all_for_type(t):
            key=candidate.get_id() or candidate.get_name()
            if key not in seen:seen.add(key);apps.append(candidate)
    return kind,default,apps

BASE_DARK='#d6dde8'
def themed_color(c):
    base,top,nav,side,active,card,line,selected,fg,muted,ac=theme_colors
    if c in ('#e7ecf6','#edf1fa','#ffffff',BASE_DARK):return fg
    if c in ('#9ba9bd','#9daabd','#aab8cb','#b3c0d2','#bac5d6','#9daec5','#b5c2d4'):return muted
    if c=='#80baff':return ac
    return c
def logo():
    candidates=[Path(os.environ.get('XDG_DATA_HOME',H+'/.local/share'))/'icons/hicolor/scalable/apps/org.cappyfiles.CappyFiles.svg',Path(__file__).with_name('cappy-logo.svg'),Path('/usr/share/icons/hicolor/scalable/apps/org.cappyfiles.CappyFiles.svg')]
    for path in candidates:
        if path.is_file():return QIcon(str(path))
    # Built-in fallback for systems without the original icon.
    return ico('pug')
ICON_MAP={'gold':'folder','drive':'drive-harddisk','Home':'user-home','Desktop':'user-desktop','Documents':'folder-documents','Downloads':'folder-download','Pictures':'folder-pictures','Music':'folder-music','Videos':'folder-videos','trash':'user-trash',PC:'computer'}
def content_icon(key,fallback=None):
    name=ICON_MAP.get(key[4:] if key.startswith('tile') else key, key)
    if appearance_value('icons','Cappy')!='Cappy':
        icon=QIcon.fromTheme(name)
        if not icon.isNull():return icon
    return fallback or ico(key)
def tab_icon(path,selected=False):
    # The monitor is application chrome, not arbitrary third-party artwork.
    if path==PC:return ico(PC,surface_accent('title','tab' if selected else None))
    return content_icon('trash' if path==TRASH else 'gold')
def file_icon(name,folder):
    if folder:return content_icon('gold')
    mime=QMimeDatabase().mimeTypeForFile(name,QMimeDatabase.MatchExtension)
    kind=mime.name().split('/')[0]
    fallback=ico({'image':'Pictures','audio':'Music','video':'Videos'}.get(kind,'Documents'),{'image':colors[1],'audio':colors[4],'video':colors[2],'application':colors[0]}.get(kind,BASE_DARK))
    if appearance_value('icons','Cappy')!='Cappy':
        for k in (mime.iconName(),mime.genericIconName()):
            ic=QIcon.fromTheme(k)
            if not ic.isNull():return ic
    return fallback

colors=['#77baff','#aa9cff','#66dabb','#ffb573','#ef8ab4','#8ed1ff']
@lru_cache(None)
def ico(key,c='#d6dde8'):
    c=themed_color(c)
    d=paths.get(key,paths['folder'])
    body=f'<path d="{d}" stroke="{c}" stroke-width="{3.6 if key=="more" else 1.7}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
    if key=='gold' or key.startswith('tile'):
        body='<path fill="#e4982c" d="M1 6Q1 4 3 4h6l3 2h9q2 0 2 2v10H1z"/><rect x="3" y="7" width="18" height="9" rx="1" fill="#fff1c8"/><rect x="1" y="8" width="22" height="13" rx="2" fill="#ffcb5b"/><path d="M2 19h20" stroke="#f4b549"/>'
        if key.startswith('tile'):body+=f'<path transform="translate(6 8.5) scale(.5)" d="{paths.get(key[4:],paths["Home"])}" fill="none" stroke="#89591e" stroke-width="2"/>'
    if key=='pug':body='<rect x="1" y="6" width="22" height="15" rx="3" fill="#268bdb"/><path d="M2 5h9l3 4H2z" fill="#166ab5"/><ellipse cx="12" cy="14" rx="7" ry="6" fill="#e5bd8b"/><path d="M6 9 3 14 6 16 8 10M18 9 21 14 18 16 16 10" fill="#38251c"/><ellipse cx="12" cy="16" rx="4" ry="3" fill="#50392e"/><circle cx="9" cy="13" r="1.5" fill="#231c19"/><circle cx="15" cy="13" r="1.5" fill="#231c19"/><circle cx="12" cy="15" r="1.5" fill="#171312"/>'
    if key=='drive':body='<path fill="#afc1d8" d="M4 5h16l3 10H1z"/><rect x="1" y="14" width="22" height="6" rx="1.5" fill="#72859e"/><path stroke="#77f5cc" d="M17 17h3"/><path stroke="#cddbeb" d="M4 17h7"/>'
    pix=QPixmap(96,96);pix.fill(Qt.transparent)
    painter=QPainter(pix);QSvgRenderer(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'.encode()).render(painter);painter.end()
    return QIcon(pix)
def row(vertical=False,gap=4,pad=0):
    w=QWidget();l=(QVBoxLayout if vertical else QHBoxLayout)(w);l.setContentsMargins(*([pad]*4));l.setSpacing(gap);return w,l
def label(s,px=13,c='#e7ecf6',bold=False):
    w=QLabel(s);w.setTextFormat(Qt.PlainText);w.setProperty('tone',c);w.setProperty('fontPx',px);w.setProperty('bold',bold);style_label(w);return w
def is_drive_card(widget):
    parent=widget
    while parent is not None:
        if parent.objectName()=='driveTile':return True
        parent=parent.parentWidget()
    return False
def style_label(w):
    tone=w.property('tone');surface=widget_surface(w)
    c=themed_color(tone)
    if theme_name=='Liquid Glass':
        if tone in ('#e7ecf6','#edf1fa','#ffffff',BASE_DARK):c=surface_ink(surface)
        elif tone in ('#9ba9bd','#9daabd','#aab8cb','#b3c0d2','#bac5d6','#9daec5','#b5c2d4'):c=surface_ink(surface,True)
        elif tone=='#80baff':c=surface_accent(surface)
    if theme_name=='Liquid Glass' and is_drive_card(w):
        bg=tinted_surface('main','card');ink=component_ink('main','card')
        if tone=='#80baff':c=surface_accent('main','card')
        elif tone in ('#9ba9bd','#9daabd','#aab8cb','#b3c0d2','#bac5d6','#9daec5','#b5c2d4'):
            candidate='#c0c4ca' if ink=='#f5f6f8' else '#454951';c=candidate if contrast_ratio(bg,candidate)>=4.5 else ink
        else:c=ink
    px=max(10,w.property('fontPx')+appearance_profile()['fontSize']-14)
    w.setStyleSheet(f'font-size:{px}px;color:{c};font-weight:{600 if w.property("bold") else 400};background:transparent')
def btn(k,tip,fn=None,s='',color='#d6dde8'):
    b=QToolButton(); b.setToolTip(tip);b.setAccessibleName(tip);b.setAutoRaise(True);b.setFocusPolicy(Qt.NoFocus)
    if k:b.setProperty('iconKey',k);b.setProperty('iconColor',color);b.setProperty('iconRole','accent' if color==accent or color=='#80baff' else 'foreground' if color==BASE_DARK else 'custom');b.setIcon(ico(k,color));b.setIconSize(QSize(18,18))
    if s:b.setText(s.replace('&','&&'));b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if k else Qt.ToolButtonTextOnly)
    if fn:b.clicked.connect(lambda checked=False:fn())
    return b
def menu(w,items,pos=None):
    m=QMenu(w)
    for item in items:
        if not item:m.addSeparator();continue
        name,fn,*state=item;a=m.addAction(name);a.triggered.connect(lambda checked=False,f=fn:f())
        if state:a.setCheckable(True);a.setChecked(state[0])
    m.exec(pos or w.mapToGlobal(QPoint(0,w.height())));m.deleteLater()
def bar(value,c=accent):
    b=QProgressBar();b.setRange(0,1000);b.setValue(round(1000*value));b.setTextVisible(False);b.setFixedHeight(6)
    b.setStyleSheet(f'QProgressBar{{background:{theme_colors[6]};border:0;border-radius:3px}}QProgressBar::chunk{{background:{c};border-radius:3px}}');return b
def drives():
    found={}
    for v in QStorageInfo.mountedVolumes():
        p=v.rootPath()
        if v.isReady() and (p in ['/',H,'/home'] or p.startswith(('/run/media/','/media/','/mnt/'))) and v.bytesTotal()>0:
            key=bytes(v.device())
            if key not in found or p=='/':found[key]=(p,'Local disk' if p=='/' else v.name() or title(p),v.bytesTotal(),v.bytesAvailable())
    return sorted(found.values())
def windows_volumes(blocks=None):
    if blocks is None:
        try:
            raw=subprocess.run(['lsblk','-J','-b','-e','7','-o','NAME,PATH,TYPE,FSTYPE,LABEL,PARTLABEL,PARTTYPE,SIZE,MOUNTPOINTS'],capture_output=True,text=True,timeout=1.5,check=True)
            blocks=json.loads(raw.stdout)['blockdevices']
        except (OSError,ValueError,subprocess.SubprocessError,KeyError):return []
    out=[]
    def visit(dev):
        fs=(dev.get('fstype') or '').lower();label_=dev.get('label') or '';part=dev.get('partlabel') or '';guid=(dev.get('parttype') or '').lower();n=int(dev.get('size') or 0)
        type_=dev.get('type');windows=fs in ('ntfs','ntfs3','bitlocker','exfat') and type_ in ('part','disk') and n>=8*1024**3 and guid not in ('de94bba4-06d1-4d40-a16a-bfd50179d6ac','c12a7328-f81f-11d2-ba4b-00a0c93ec93b','e3c9e316-0b5c-4db8-817d-f92df00215ae') and not re.search(r'(^|[ _-])(recovery|efi|reserved|winre)([ _-]|$)',label_+' '+part,re.I)
        if windows:
            children=dev.get('children') or [];clear=next((c for c in children if c.get('type')=='crypt'),None);active=clear or dev
            mount=next((m for m in (active.get('mountpoints') or []) if m and m.startswith('/') and not m.startswith('/boot')),None)
            name=label_ or ('Windows drive' if fs in ('ntfs','ntfs3','bitlocker') else 'Windows data')
            out.append(dict(device=dev['path'],active=active['path'],name=name,total=n,mount=mount,locked=fs=='bitlocker' and not clear,fs=fs))
            return
        for child in dev.get('children') or []:visit(child)
    for dev in blocks:visit(dev)
    return sorted(out,key=lambda x:(not bool(x['mount']),x['name'].lower()))
def device_mount(volume,passphrase=None):
    if Gio is None:raise RuntimeError('PyGObject and UDisks2 are required to mount Windows drives.')
    # Communicate directly with the system service. Credentials never enter argv or preferences.
    bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
    dest='org.freedesktop.UDisks2';prefix='/org/freedesktop/UDisks2'
    def call(path,iface,method,args=None,timeout=120000):
        return bus.call_sync(dest,path,iface,method,args,None,Gio.DBusCallFlags.NONE,timeout,None)
    objects=call(prefix,'org.freedesktop.DBus.ObjectManager','GetManagedObjects',timeout=5000).unpack()[0]
    obj=next((p for p,ifaces in objects.items() if 'org.freedesktop.UDisks2.Block' in ifaces and bytes(ifaces['org.freedesktop.UDisks2.Block'].get('Device',[])).rstrip(b'\0').decode(errors='replace')==volume['device']),None)
    if not obj:raise RuntimeError('Drive is no longer available.')
    enc=objects[obj].get('org.freedesktop.UDisks2.Encrypted')
    if enc is not None:
        clear=enc.get('CleartextDevice','/')
        if clear=='/':
            if not passphrase:raise RuntimeError('Unlock requires your BitLocker password or recovery key.')
            clear=call(obj,'org.freedesktop.UDisks2.Encrypted','Unlock',GLib.Variant('(sa{sv})',(passphrase,{'read-only':GLib.Variant('b',True)}))).unpack()[0]
        obj=clear
    mount=call(obj,'org.freedesktop.UDisks2.Filesystem','Mount',GLib.Variant('(a{sv})',({'options':GLib.Variant('s','ro')},))).unpack()[0]
    if not mount.startswith('/') or not os.path.isdir(mount):raise RuntimeError('The mounted location was not returned by UDisks.')
    return mount
def file_category(path):
    ext=Path(path).suffix.lower()
    parts=path.casefold().split('/')
    if ('steamapps' in parts and any(k in parts for k in ('common','workshop','compatdata','shadercache'))) or any(k in parts for k in ('lutris','games','heroic','roms')) or ext in {'.gba','.nes','.sfc','.n64','.nds','.3ds','.xci','.nsp','.pak','.vpk','.wad','.rom','.unity3d','.pck'}:
        return 'Games'
    mime=mimetypes.guess_type(path)[0] or ''
    if mime.startswith('image/') or ext in {'.raw','.cr2','.heic','.avif','.psd','.xcf'}:return 'Photos & images'
    if mime.startswith('video/') or ext in {'.mkv','.webm'}:return 'Videos'
    if mime.startswith('audio/') or ext in {'.flac','.opus'}:return 'Music & audio'
    if ext in {'.zip','.7z','.rar','.gz','.xz','.bz2','.zst','.tar','.iso'}:return 'Archives & disk images'
    if ext in {'.appimage','.rpm','.deb','.msi','.exe','.so','.dll','.flatpak','.desktop'} or 'application/x-executable'==mime:return 'Apps & packages'
    if ext in {'.py','.rs','.cpp','.h','.c','.js','.ts','.json','.toml','.yaml','.yml','.css','.html','.sh','.go','.java','.cs','.sql','.xml'}:return 'Code & project files'
    if mime.startswith('text/') or ext in {'.pdf','.doc','.docx','.odt','.xlsx','.ods','.pptx','.epub','.md','.csv','.rtf'}:return 'Documents'
    return 'Other files'
CATEGORY_COLORS={'Games':'#ae95ed','Photos & images':'#57b4df','Videos':'#e58b9c','Music & audio':'#51c4a7','Archives & disk images':'#e5af66','Apps & packages':'#7299e4','Code & project files':'#a0c77e','Documents':'#cba2d7','Other files':'#9fa8b7'}
def mounted_points():
    try:
        return {re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),line.split()[4]) for line in Path('/proc/self/mountinfo').read_text().splitlines()}
    except (OSError,IndexError):return set()
class Worker(QObject):
    result=Signal(int,object)
    progress=Signal(int,str)
    snapshot=Signal(int,object)
def scan_mount_policy(path):
    mounts=mounted_points();allowed=set()
    if path=='/' and '/home' in mounts:
        try:
            root,home=QStorageInfo('/'),QStorageInfo('/home')
            if root.device()==home.device() and bytes(root.fileSystemType())==b'btrfs':allowed.add('/home')
        except Exception:pass
    return mounts-{path}-allowed,allowed
def native_usage(path,stop,progress,classify,snapshot):
    helper=Path(__file__).with_name('cappy-scan')
    if not helper.is_file() or not os.access(helper,os.X_OK):return None
    path=os.path.abspath(path)
    excluded,allowed=scan_mount_policy(path)
    args=[str(helper),path,'1' if classify else '0',str(min(6,max(2,os.cpu_count() or 2)))]
    for v in sorted(excluded):
        if v.startswith(path.rstrip('/')+'/'):args.extend(['exclude',v])
    for v in allowed:args.extend(['allow',v])
    proc=None;start=time.monotonic()
    try:
        proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
        selector=selectors.DefaultSelector();selector.register(proc.stdout,selectors.EVENT_READ);pending=b'';final=None
        with selector:
            while not stop.is_set():
                events=selector.select(.15)
                if not events:
                    if proc.poll() is not None:break
                    continue
                chunk=os.read(proc.stdout.fileno(),65536)
                if not chunk:break
                pending+=chunk
                while b'\n' in pending:
                    line,pending=pending.split(b'\n',1);fields=line.split(b'\t')
                    if len(fields)<15:continue
                    total,count,allocated,errors,skipped=map(int,fields[1:6])
                    values=list(map(int,fields[6:15]))
                    groups=[]
                    for field in fields[15:]:
                        name,n=field.split(b':',1);groups.append((os.fsdecode(bytes.fromhex(name.decode())),int(n)))
                    names=list(CATEGORY_COLORS)
                    cats=[(names[i],n) for i,n in enumerate(values) if n]
                    data=dict(groups=sorted(groups,key=lambda x:-x[1]),categories=sorted(cats,key=lambda x:-x[1]),total=total,count=count,errors=errors,allocated=allocated,skipped=skipped,complete=fields[0]==b'F',elapsed=time.monotonic()-start,engine='Native')
                    if data['complete']:final=data
                    else:
                        progress(count,total)
                        if snapshot:snapshot(data)
                if final is not None:break
        if stop.is_set():return dict(groups=[],categories=[],total=0,count=0,errors=0,allocated=0,skipped=0,complete=False)
        if proc.wait(timeout=1)==0 and final is not None:return final
    except (OSError,ValueError,subprocess.SubprocessError):pass
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=.5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    return None
def walk_usage(path,stop,progress=lambda *_:None,classify=True,snapshot=None):
    if not os.path.lexists(path):raise FileNotFoundError(path)
    native=native_usage(path,stop,progress,classify,snapshot)
    if native is not None:return native
    return python_usage(path,stop,progress,classify,snapshot)
@lru_cache(maxsize=1024)
def category_ext(ext):
    return file_category('sample'+ext)

def python_usage(path,stop,progress=lambda *_:None,classify=True,snapshot=None):
    total=count=errors=allocated=skipped=0;groups={};categories={};seen=set()
    path=os.path.abspath(path);device=os.lstat(path).st_dev;excluded,allowed=scan_mount_policy(path)
    devices={device}
    for m in allowed:
        try:devices.add(os.stat(m).st_dev)
        except OSError:pass
    started=last=time.monotonic()
    def report(complete):
        return dict(groups=sorted(groups.items(),key=lambda x:-x[1]),categories=sorted(categories.items(),key=lambda x:-x[1]),total=total,count=count,errors=errors,allocated=allocated,skipped=skipped,complete=complete,elapsed=time.monotonic()-started,engine='Python')
    parts=path.casefold().split('/');steam='steamapps' in parts;games=any(x in parts for x in ('games','roms','lutris','heroic')) or steam and any(x in parts for x in ('common','compatdata','workshop','shadercache'))
    pending=[(path,None,games,steam)]
    def add_file(st,group,name,game):
        nonlocal total,count,allocated
        if st.st_nlink>1:
            key=(st.st_dev,st.st_ino)
            if key in seen:return
            seen.add(key)
        n=st.st_size;total+=n;count+=1;allocated+=st.st_blocks*512;groups[group]=groups.get(group,0)+n
        if classify:
            k='Games' if game else category_ext(os.path.splitext(name)[1].lower());categories[k]=categories.get(k,0)+n
    if os.path.islink(path):skipped+=1;return report(True)
    if os.path.isfile(path):add_file(os.lstat(path),'Files in this folder',os.path.basename(path),games);return report(True)
    while pending and not stop.is_set():
        current,group,games,steam=pending.pop()
        try:
            with os.scandir(current) as entries:
                for e in entries:
                    if stop.is_set():break
                    try:
                        if e.is_symlink() or e.path in excluded:skipped+=1;continue
                        st=e.stat(follow_symlinks=False)
                        if st.st_dev not in devices or stat.S_ISLNK(st.st_mode):skipped+=1;continue
                        if stat.S_ISDIR(st.st_mode):
                            g=group or e.name;groups.setdefault(g,0);name=e.name.casefold();steam2=steam or name=='steamapps';game2=games or name in ('games','roms','lutris','heroic') or steam2 and name in ('common','compatdata','workshop','shadercache')
                            pending.append((e.path,g,game2,steam2))
                        elif stat.S_ISREG(st.st_mode):add_file(st,group or 'Files in this folder',e.name,games)
                    except OSError:errors+=1
            now=time.monotonic()
            if now-last>.75:
                last=now;progress(count,total)
                if snapshot:snapshot(report(False))
        except OSError:errors+=1
    return report(not stop.is_set())
def scan(bus,token,stop,path):
    data=walk_usage(path,stop,lambda count,total:bus.progress.emit(token,f'{count:,} files   ·   {size(total)}'),snapshot=lambda data:bus.snapshot.emit(token,data))
    if not stop.is_set():bus.result.emit(token,data)
# File mutations deliberately fail closed: no clobber, no copy-and-delete fallback,
# and no traversal of symbolic links or mounted filesystems during copies.
class TransferCancelled(Exception):pass
def file_identity(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def stable_path(path):
    if not isinstance(path,str) or not os.path.isabs(path):raise ValueError('Only local absolute paths are supported.')
    path=os.path.abspath(path)
    return os.path.join(os.path.realpath(os.path.dirname(path)),os.path.basename(path)) if path!='/' else '/'
def protected_mutation(path):
    path=stable_path(path)
    roots={'/',H,os.path.realpath(H),'/home','/usr','/etc','/var','/boot','/opt','/root','/bin','/sbin','/lib','/lib64','/proc','/sys','/dev','/run','/mnt','/media'}
    mounts=mounted_points()
    if path in roots or path in mounts or any(m.startswith(path.rstrip('/')+'/') for m in mounts):raise PermissionError('Protected folder or mounted filesystem: '+path)
    if any(path==p or path.startswith(p+'/') for p in ('/proc','/sys','/dev')):
        raise PermissionError('System virtual files cannot be modified.')
    return path
def trash_location(path):
    # Do not treat XDG-managed trash internals as normal file destinations.
    parts=Path(path).parts
    if any(part=='.Trash' or re.fullmatch(r'\.Trash-\d+',part) for part in parts):return True
    data=Path(os.path.realpath(os.environ.get('XDG_DATA_HOME',H+'/.local/share')))
    return Path(path).is_relative_to(data/'Trash')
def destination_folder(path):
    folder=os.path.realpath(os.path.abspath(path))
    if not os.path.isdir(folder):raise FileNotFoundError('Destination folder is unavailable: '+folder)
    if trash_location(folder):raise PermissionError('Use Move to Trash or Restore, not file transfers into the Recycle Bin.')
    if any(folder==p or folder.startswith(p+'/') for p in ('/proc','/sys','/dev')):raise PermissionError('System virtual files cannot be modified.')
    if not os.access(folder,os.W_OK) or os.statvfs(folder).f_flag & getattr(os,'ST_RDONLY',1):
        raise PermissionError('Destination is read-only: '+folder)
    return folder
def no_clobber_rename(source,target,expected=None,expected_parent=None):
    """Linux atomic rename, with absolutely no overwrite fallback."""
    source=stable_path(source);target=stable_path(target)
    if source==target:raise FileExistsError('Source and destination are the same.')
    oldfd=os.open(os.path.dirname(source),os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        newfd=os.open(os.path.dirname(target),os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
        try:
            dst_st=os.fstat(newfd)
            if expected_parent is not None and (dst_st.st_dev,dst_st.st_ino)!=expected_parent:raise OSError('Destination folder changed before the operation.')
            name=os.path.basename(source);newname=os.path.basename(target)
            before=os.stat(name,dir_fd=oldfd,follow_symlinks=False)
            if expected is not None and file_identity(before)!=expected:raise OSError('Source changed before the operation: '+source)
            libc=ctypes.CDLL(None,use_errno=True)
            rename=getattr(libc,'renameat2',None)
            if rename is None:raise OSError('Atomic no-overwrite rename is unavailable on this system.')
            rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];rename.restype=ctypes.c_int
            if rename(oldfd,os.fsencode(name),newfd,os.fsencode(newname),1)!=0:
                err=ctypes.get_errno()
                if err==errno.EXDEV:raise OSError(errno.EXDEV,'Cross-filesystem moves are disabled. Copy first; then move the original to Trash if desired.')
                if err in (errno.ENOSYS,errno.EINVAL,errno.EOPNOTSUPP):raise OSError(err,'This filesystem does not support an atomic no-overwrite rename.')
                raise OSError(err,os.strerror(err),target)
        finally:os.close(newfd)
    finally:os.close(oldfd)
def transfer_plan(paths,destination,move=False,identities=None):
    folder=destination_folder(destination);parent_st=os.stat(folder);parent_identity=(parent_st.st_dev,parent_st.st_ino);plan=[];seen=set();targets=set()
    for path in paths:
        source=stable_path(path)
        if source in seen:continue
        seen.add(source)
        if source=='/' or trash_location(source):raise PermissionError('Use the dedicated Recycle Bin or drive controls for this location.')
        if move:protected_mutation(source)
        st=os.lstat(source);ident=file_identity(st)
        if identities is not None and identities.get(source)!=ident:raise OSError('A selected file changed since it was selected: '+source)
        if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode)):
            raise OSError('Unsupported special file: '+source)
        if source in mounted_points():raise PermissionError('Select the contents of a mounted drive instead of the mount itself.')
        target=os.path.join(folder,os.path.basename(source))
        if target in targets or os.path.lexists(target):raise FileExistsError('Destination already exists; nothing will be overwritten:\n'+target)
        targets.add(target)
        if stat.S_ISDIR(st.st_mode) and os.path.commonpath([source,folder])==source:raise ValueError('A folder cannot be transferred into itself.')
        if move and st.st_dev!=os.stat(folder).st_dev:raise OSError('Cross-filesystem moves are disabled. Copy first, then Trash the original explicitly.')
        plan.append((source,target,ident,parent_identity))
    for source,_,ident,_parent in plan:
        if stat.S_ISDIR(ident[2]) and any(other!=source and os.path.commonpath((source,other))==source for other,_,_,_parent in plan):
            raise ValueError('Select a folder or its contents, not both in the same transfer.')
    if not plan:raise ValueError('No local files to transfer.')
    return plan
def check_cancel(stop):
    if stop.is_set():raise TransferCancelled('Transfer cancelled.')
def copy_metadata_fd(srcfd,dstfd,st):
    # Copy ordinary permission bits and time stamps; never create a setuid/setgid file.
    # User extended attributes are copied where the destination supports them.
    os.fchmod(dstfd,stat.S_IMODE(st.st_mode)&0o777)
    try:
        for attr in os.listxattr(srcfd):
            if attr in ('system.posix_acl_access','system.posix_acl_default'):
                try:os.setxattr(dstfd,attr,os.getxattr(srcfd,attr))
                except OSError as e:raise RuntimeError('Destination cannot preserve the source access permissions.') from e
            elif attr.startswith('user.'):
                try:os.setxattr(dstfd,attr,os.getxattr(srcfd,attr))
                except OSError as e:
                    if e.errno not in (errno.ENOTSUP,errno.EOPNOTSUPP,errno.EPERM,errno.EACCES):raise
    except OSError as e:
        if e.errno not in (errno.ENOTSUP,errno.EOPNOTSUPP,errno.EPERM,errno.EACCES):raise
    os.utime(dstfd,ns=(st.st_atime_ns,st.st_mtime_ns))
def sync_directory(fd):
    try:os.fsync(fd)
    except OSError as e:
        if e.errno not in (errno.EINVAL,errno.ENOTSUP,errno.EOPNOTSUPP):raise
def copy_node(srcfd,name,source_display,target,rootdev,mounts,stop,progress):
    check_cancel(stop)
    before=os.stat(name,dir_fd=srcfd,follow_symlinks=False)
    kind=before.st_mode
    if stat.S_ISLNK(kind):
        link=os.readlink(name,dir_fd=srcfd)
        os.symlink(link,target)
        if file_identity(os.stat(name,dir_fd=srcfd,follow_symlinks=False))!=file_identity(before):raise OSError('Symbolic link changed during copy: '+source_display)
        return
    if before.st_dev!=rootdev or source_display in mounts:raise OSError('Copy would cross a mounted filesystem: '+source_display)
    if stat.S_ISDIR(kind):
        readfd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=srcfd)
        try:
            st=os.fstat(readfd)
            if file_identity(st)!=file_identity(before):raise OSError('Folder changed during copy: '+source_display)
            os.mkdir(target,0o700)
            with os.scandir(readfd) as scan:
                for child in scan:
                    check_cancel(stop)
                    copy_node(readfd,child.name,os.path.join(source_display,child.name),os.path.join(target,child.name),rootdev,mounts,stop,progress)
            if file_identity(os.fstat(readfd))!=file_identity(st):raise OSError('Folder changed during copy: '+source_display)
            writefd=os.open(target,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:copy_metadata_fd(readfd,writefd,st);sync_directory(writefd)
            finally:os.close(writefd)
        finally:os.close(readfd)
        return
    if not stat.S_ISREG(kind):raise OSError('Unsupported special file: '+source_display)
    readfd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=srcfd)
    try:
        st=os.fstat(readfd)
        if not stat.S_ISREG(st.st_mode) or file_identity(st)!=file_identity(before):raise OSError('File changed before copy: '+source_display)
        writefd=os.open(target,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:
            src_hash=hashlib.blake2b(digest_size=32);written=0
            while True:
                check_cancel(stop);chunk=os.read(readfd,1024*1024)
                if not chunk:break
                src_hash.update(chunk);view=memoryview(chunk)
                while view:
                    n=os.write(writefd,view)
                    if n<=0:raise OSError('Incomplete write.')
                    view=view[n:]
                written+=len(chunk);progress(len(chunk))
            if file_identity(os.fstat(readfd))!=file_identity(st) or written!=st.st_size:raise OSError('Source changed during copy: '+source_display)
            os.fsync(writefd);os.lseek(writefd,0,os.SEEK_SET);check_hash=hashlib.blake2b(digest_size=32)
            while True:
                check_cancel(stop);chunk=os.read(writefd,1024*1024)
                if not chunk:break
                check_hash.update(chunk)
            if check_hash.digest()!=src_hash.digest() or os.fstat(writefd).st_size!=written:raise OSError('Copy verification failed: '+source_display)
            copy_metadata_fd(readfd,writefd,st);os.fsync(writefd)
        finally:os.close(writefd)
    finally:os.close(readfd)
def cleanup_stage(stage,identity):
    # Only remove the staging directory created by this operation, never user paths.
    try:
        st=os.lstat(stage)
        if (st.st_dev,st.st_ino)!=identity or not stat.S_ISDIR(st.st_mode):return
        shutil.rmtree(stage,ignore_errors=True)
    except OSError:pass
def verified_copy(source,target,expected,stop,progress=lambda n:None,expected_parent=None):
    check_cancel(stop);source=stable_path(source);target=stable_path(target)
    parent=destination_folder(os.path.dirname(target));parent_st=os.stat(parent);parent_identity=(parent_st.st_dev,parent_st.st_ino)
    if expected_parent is not None and parent_identity!=expected_parent:raise OSError('Destination folder changed before copy.')
    if os.path.lexists(target):raise FileExistsError('Destination already exists: '+target)
    stage=tempfile.mkdtemp(prefix='.cappy-transfer-',dir=parent);st=os.lstat(stage);identity=(st.st_dev,st.st_ino)
    output=os.path.join(stage,'payload')
    try:
        srcfd=os.open(os.path.dirname(source),os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
        try:
            current=os.stat(os.path.basename(source),dir_fd=srcfd,follow_symlinks=False)
            if file_identity(current)!=expected:raise OSError('Source changed before copy: '+source)
            copy_node(srcfd,os.path.basename(source),source,output,current.st_dev,mounted_points(),stop,progress)
            if file_identity(os.stat(os.path.basename(source),dir_fd=srcfd,follow_symlinks=False))!=expected:raise OSError('Source changed during copy: '+source)
        finally:os.close(srcfd)
        check_cancel(stop)
        no_clobber_rename(output,target,file_identity(os.lstat(output)),parent_identity)
    finally:cleanup_stage(stage,identity)
def run_transfer(plan,move,stop,notify=lambda message:None):
    completed=[];total_bytes=0;last=0.
    def progress(n):
        nonlocal total_bytes,last
        total_bytes+=n;now=time.monotonic()
        if now-last>.2:notify(f'Copying and verifying… {size(total_bytes)}');last=now
    for source,target,expected,parent_identity in plan:
        try:
            check_cancel(stop);notify(('Moving ' if move else 'Copying ')+os.path.basename(source)+'…')
            if move:
                protected_mutation(source)
                if destination_folder(os.path.dirname(target))!=os.path.dirname(target):raise OSError('Destination location changed.')
                no_clobber_rename(source,target,expected,parent_identity)
            else:verified_copy(source,target,expected,stop,progress,parent_identity)
            completed.append((source,target))
        except TransferCancelled:return {'completed':completed,'total':len(plan),'cancelled':True,'error':''}
        except Exception as e:return {'completed':completed,'total':len(plan),'cancelled':False,'error':str(e)}
    return {'completed':completed,'total':len(plan),'cancelled':False,'error':''}

def trash_roots():
    roots=[(Path(os.environ.get('XDG_DATA_HOME',H+'/.local/share'))/'Trash',None)]
    uid=os.getuid()
    for mount in sorted(mounted_points()):
        if mount=='/':continue
        base=Path(mount)
        for root in (base/'.Trash'/str(uid),base/f'.Trash-{uid}'):
            try:
                st=root.lstat()
                if stat.S_ISDIR(st.st_mode) and st.st_uid==uid and not root.is_symlink():roots.append((root,base))
            except OSError:pass
    return roots
def read_trash():
    records=[]
    for root,mount in trash_roots():
        try:
            for child in (root,root/'info',root/'files'):
                st=child.lstat()
                if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid():raise OSError('Unsafe Trash directory.')
            infos=list((root/'info').glob('*.trashinfo'))
        except OSError:continue
        for info in infos:
            try:
                if info.is_symlink():continue
                cp=configparser.ConfigParser(interpolation=None);cp.read(info,encoding='utf-8')
                original=Path(unquote(cp['Trash Info']['Path']))
                if not original.is_absolute():
                    if mount is None:continue
                    original=mount/original
                    if not original.resolve(strict=False).is_relative_to(mount):continue
                data=root/'files'/info.name[:-10]
                st=data.lstat()
                date=cp['Trash Info'].get('DeletionDate','').replace('T',' ')
                records.append((str(data),str(info),str(original),date,st.st_size if not stat.S_ISDIR(st.st_mode) else -1))
            except (OSError,ValueError,KeyError,configparser.Error):continue
    return sorted(records,key=lambda r:r[3],reverse=True)
def restore_record(record,destination=None,stop=None):
    data,info,original,*_=record
    roots=[Path(os.path.realpath(root)) for root,_ in trash_roots() if not root.is_symlink() and not (root/'info').is_symlink() and not (root/'files').is_symlink()]
    data,info=stable_path(data),stable_path(info)
    if not any(Path(data).parent==root/'files' and Path(info).parent==root/'info' and Path(info).name==Path(data).name+'.trashinfo' for root in roots):
        raise PermissionError('The Recycle Bin record is no longer valid.')
    original=stable_path(original)
    if destination is not None:original=os.path.join(destination_folder(destination),os.path.basename(original))
    parent=destination_folder(os.path.dirname(original));original=os.path.join(parent,os.path.basename(original));parent_st=os.stat(parent);parent_id=(parent_st.st_dev,parent_st.st_ino)
    if any(m==data or m.startswith(data.rstrip('/')+'/') for m in mounted_points()):raise OSError('Cannot restore a mounted filesystem.')
    st=os.lstat(data);metadata=os.lstat(info)
    if not stat.S_ISREG(metadata.st_mode):raise OSError('Invalid Recycle Bin metadata.')
    try:no_clobber_rename(data,original,file_identity(st),parent_id)
    except OSError as exc:
        if exc.errno!=errno.EXDEV:raise
        # Restore across volumes by verified copy. Retain the original trash entry.
        verified_copy(data,original,file_identity(st),stop or threading.Event(),expected_parent=parent_id);return 'copied'
    # This is metadata only. Never unlink a changed or substituted entry.
    try:
        if file_identity(os.lstat(info))==file_identity(metadata):os.unlink(info)
    except OSError:pass
    return 'restored'
def delete_record(record):
    raise PermissionError('Permanent deletion is disabled in Cappy Files. Use the system Trash manager if you intentionally want to empty it.')
CAPPY_DESKTOP_ID='org.cappyfiles.Preview.desktop'
def default_file_manager():
    try:
        r=subprocess.run(['xdg-mime','query','default','inode/directory'],capture_output=True,text=True,timeout=5)
        if r.returncode==0 and r.stdout.strip():return r.stdout.strip()
    except (OSError,subprocess.TimeoutExpired):pass
    if Gio:
        try:
            app=Gio.AppInfo.get_default_for_type('inode/directory',False)
            if app:return app.get_id() or ''
        except Exception:pass
    return ''
def desktop_display_name(desktop_id):
    if not desktop_id:return 'No default reported'
    if desktop_id==CAPPY_DESKTOP_ID:return 'Cappy Files Preview'
    if Gio:
        try:
            app=Gio.DesktopAppInfo.new(desktop_id)
            if app:return app.get_display_name()
        except Exception:pass
    return desktop_id.removesuffix('.desktop')
def register_cappy_launcher():
    data=Path(os.environ.get('XDG_DATA_HOME',H+'/.local/share'));apps=data/'applications';apps.mkdir(parents=True,exist_ok=True)
    launcher=apps/CAPPY_DESKTOP_ID
    def quote(value):
        return '"'+str(value).replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%')+'"'
    script=Path(__file__).resolve()
    icon=next((p for p in (script.with_name('cappy-logo.svg'),data/'icons/hicolor/scalable/apps/org.cappyfiles.CappyFiles.svg') if p.is_file()),None)
    text=f"""[Desktop Entry]
Type=Application
Name=Cappy Files Preview
Comment=Browse files and analyze storage
Exec={quote(sys.executable)} {quote(script)} %f
Icon={str(icon) if icon else 'system-file-manager'}
Terminal=false
Categories=Utility;FileManager;
MimeType=inode/directory;
StartupNotify=true
X-CappyFiles-Preview=true
"""
    if os.path.lexists(launcher):
        if launcher.is_symlink() or not launcher.is_file():raise OSError('Refusing to replace an unexpected launcher path.')
        existing=launcher.read_text()
        if 'Name=Cappy Files Preview' not in existing and 'X-CappyFiles-Preview=true' not in existing:raise OSError('A different application owns this launcher name.')
        if existing==text:return launcher
    fd,tmp=tempfile.mkstemp(prefix='.cappy-launcher-',dir=apps)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(text);f.flush();os.fsync(f.fileno());os.fchmod(f.fileno(),0o644)
        os.replace(tmp,launcher)
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)
    try:subprocess.run(['update-desktop-database',str(apps)],capture_output=True,timeout=5)
    except (OSError,subprocess.TimeoutExpired):pass
    return launcher
def set_file_manager(desktop_id):
    if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.desktop',desktop_id):raise ValueError('Invalid desktop application ID.')
    if desktop_id==CAPPY_DESKTOP_ID:register_cappy_launcher()
    result=subprocess.run(['xdg-mime','default',desktop_id,'inode/directory'],capture_output=True,text=True,timeout=8)
    if result.returncode:raise OSError(result.stderr.strip() or 'The desktop refused the directory association.')
    actual=default_file_manager()
    if actual!=desktop_id:raise OSError('The desktop did not report the requested default. Check your desktop environment’s Default Applications settings.')
    return actual
def startup_folder():
    choice=prefs.get('startup','pc')
    if choice=='home' and os.path.isdir(H):return H
    if choice=='last':
        path=prefs.get('lastFolder','')
        if isinstance(path,str) and os.path.isabs(path) and os.path.isdir(path):return path
    return PC

class TitleGrip(QWidget):
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton and self.window().windowHandle():self.window().windowHandle().startSystemMove()
    def mouseDoubleClickEvent(self,e):
        if e.button()==Qt.LeftButton:self.window().toggleMax()
class FileDragMixin:
    def configureDrag(self,owner):
        self.owner=owner;self._dropRect=QRect()
        self.setDragEnabled(True);self.setAcceptDrops(True);self.viewport().setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDrop);self.setDefaultDropAction(Qt.CopyAction);self.setDragDropOverwriteMode(False)
    def startDrag(self,actions):
        self.owner.startFileDrag(self,self.owner.selected())
    def hitFolder(self,pos):
        if self.owner.path in (PC,TRASH) or self.owner.analysis:return None
        idx=self.indexAt(pos)
        if idx.isValid():
            item=self.item(idx.row(),0) if isinstance(self,QTableWidget) else self.item(idx.row())
            path=item.data(Qt.UserRole) if item else None
            if path and os.path.isdir(path):return path
        return self.owner.path
    def dragEnterEvent(self,e):self.dragMoveEvent(e)
    def dragMoveEvent(self,e):
        dest=self.hitFolder(e.position().toPoint())
        if self.owner.acceptFileDrag(e,dest):
            idx=self.indexAt(e.position().toPoint())
            self._dropRect=self.visualRect(idx) if idx.isValid() and dest!=self.owner.path else self.viewport().rect().adjusted(2,2,-2,-2)
            if isinstance(self,QTableWidget) and idx.isValid() and dest!=self.owner.path:
                self._dropRect.setLeft(1);self._dropRect.setRight(self.viewport().width()-2)
        else:self._dropRect=QRect()
        self.viewport().update()
    def dragLeaveEvent(self,e):self._dropRect=QRect();self.viewport().update();e.accept()
    def dropEvent(self,e):
        dest=self.hitFolder(e.position().toPoint());self._dropRect=QRect();self.viewport().update();self.owner.receiveFileDrop(e,dest)
    def paintEvent(self,e):
        super().paintEvent(e)
        if not self._dropRect.isNull():
            p=QPainter(self.viewport());p.setRenderHint(QPainter.Antialiasing)
            c=QColor(surface_accent('main'));p.setPen(QPen(c,2));c.setAlpha(26);p.setBrush(c);p.drawRoundedRect(QRectF(self._dropRect).adjusted(1,1,-1,-1),5,5);p.end()
class FileTable(FileDragMixin,QTableWidget):pass
class FileGrid(FileDragMixin,QListWidget):pass
class PinList(QListWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.setAcceptDrops(True);self.viewport().setAcceptDrops(True)
    def dragEnterEvent(self,e):
        if e.source() is self and not e.mimeData().hasUrls():super().dragEnterEvent(e)
        else:self.dragMoveEvent(e)
    def dragMoveEvent(self,e):
        if e.source() is self and not e.mimeData().hasUrls():super().dragMoveEvent(e);return
        item=self.itemAt(e.position().toPoint())
        if item:self.owner.acceptFileDrag(e,item.data(Qt.UserRole))
        elif not self.owner.transferBusy and e.possibleActions()&Qt.CopyAction and self.owner.dragPaths(e.mimeData()) and all(os.path.isdir(p) for p in self.owner.dragPaths(e.mimeData())):
            e.setDropAction(Qt.CopyAction);e.accept()
        else:e.ignore()
    def dropEvent(self,e):
        if e.source() is self and not e.mimeData().hasUrls():super().dropEvent(e);return
        item=self.itemAt(e.position().toPoint())
        if item:self.owner.receiveFileDrop(e,item.data(Qt.UserRole));return
        paths=self.owner.dragPaths(e.mimeData())
        if not self.owner.transferBusy and paths and all(os.path.isdir(p) for p in paths) and e.possibleActions()&Qt.CopyAction:
            e.setDropAction(Qt.CopyAction);e.accept()
            for path in paths:self.owner.pin(path)
        else:e.ignore()
class DropTabs(QTabBar):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.setAcceptDrops(True)
    def destination(self,e):
        index=self.tabAt(e.position().toPoint())
        if index<0:return None
        paths,i=self.tabData(index);path=paths[i]
        return path if os.path.isdir(path) else None
    def dragEnterEvent(self,e):self.owner.acceptFileDrag(e,self.destination(e))
    def dragMoveEvent(self,e):self.owner.acceptFileDrag(e,self.destination(e))
    def dropEvent(self,e):self.owner.receiveFileDrop(e,self.destination(e))
class DashboardCard(QWidget):
    def __init__(self,owner,path,volume,folder):
        super().__init__();self.owner=owner;self.path=path;self.volume=volume;self.folder=folder;self.press=None
        self.setAcceptDrops(volume is None and os.path.isdir(path));self.setAttribute(Qt.WA_Hover);self.setAttribute(Qt.WA_StyledBackground);self.setCursor(Qt.PointingHandCursor)
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:self.press=e.position().toPoint();e.accept()
        else:super().mousePressEvent(e)
    def mouseMoveEvent(self,e):
        if self.folder and self.press is not None and e.buttons()&Qt.LeftButton and (e.position().toPoint()-self.press).manhattanLength()>=QApplication.startDragDistance():
            self.press=None;self.owner.startFileDrag(self,[self.path])
        else:super().mouseMoveEvent(e)
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton and self.press is not None:
            self.press=None
            if self.rect().contains(e.position().toPoint()):
                if self.volume:self.owner.mountWindows(self.volume)
                else:self.owner.go(self.path)
        else:self.press=None;super().mouseReleaseEvent(e)
    def highlight(self,on):
        if bool(self.property('dropHot'))!=on:self.setProperty('dropHot',on);self.style().unpolish(self);self.style().polish(self);self.update()
    def dragEnterEvent(self,e):self.dragMoveEvent(e)
    def dragMoveEvent(self,e):self.highlight(self.owner.acceptFileDrag(e,self.path))
    def dragLeaveEvent(self,e):self.highlight(False);e.accept()
    def dropEvent(self,e):self.highlight(False);self.owner.receiveFileDrop(e,self.path)

class Explorer(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('Cappy Files');self.setWindowIcon(logo());self.setWindowFlags(Qt.Window|Qt.FramelessWindowHint);self.setAttribute(Qt.WA_TranslucentBackground,True);self.resize(1140,740);self.setMinimumSize(920,540)
        self.bus=Worker();self.bus.result.connect(self.results);self.bus.progress.connect(self.progress);self.bus.snapshot.connect(self.scanSnapshot)
        self.stop=threading.Event();self.token=0;self.path=PC;self.analysis=False;self.calculated={};self.sizeStop=threading.Event();self.sizeToken=0;self.sizeBus=Worker();self.sizeBus.result.connect(self.sizeResult);self.sizeBus.progress.connect(self.sizeProgress);self.scanCache={};self.blurActive=False;self.mountBus=Worker();self.mountBus.result.connect(self.mountResult);self.mountBusy=False;self.calculating=set()
        self.transferBusy=False;self.transferStop=threading.Event();self.transferBus=Worker();self.transferBus.progress.connect(self.transferProgress);self.transferBus.result.connect(self.transferFinished);self.dragState=None;self.cutState=None;self.transferCutToken=None;self.transferMode='copy';self.materialRegions={};root,v=row(True,0);root.setObjectName('root');root.setAutoFillBackground(False);self.setCentralWidget(root)
        def strip(name,height):
            w,l=row();w.setObjectName(name);self.materialRegions[SURFACE_WIDGETS[name]]=w;w.setFixedHeight(height);l.setContentsMargins(12,0,12,0);v.addWidget(w);return l
        l=strip('tabs',46);brand=QLabel();brand.setPixmap(logo().pixmap(31,31));brand.setToolTip('Cappy Files');l.addWidget(brand);l.addSpacing(4);self.tabs=t=DropTabs(self);t.setDrawBase(False);t.setExpanding(False);t.setMovable(True);t.setTabsClosable(False);t.setElideMode(Qt.ElideRight)
        t.tabCloseRequested.connect(self.closeTab);t.currentChanged.connect(self.activate)
        l.addWidget(t);l.addWidget(btn('plus','New tab  Ctrl+T',lambda:self.new(PC)))
        grip=TitleGrip();grip.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding);l.addWidget(grip,1)
        l.addWidget(btn('min','Minimize',self.showMinimized));self.maxBtn=btn('max','Maximize / restore',self.toggleMax);l.addWidget(self.maxBtn);close=btn('close','Close window',self.close);close.setObjectName('winClose');l.addWidget(close)
        QApplication.instance().installEventFilter(self)
        l=strip('nav',54);l.addWidget(btn('side','Toggle navigation pane',self.toggleSide));l.addSpacing(5)
        self.back=btn('back','Back  Alt+Left',lambda:self.history(-1));self.next=btn('next','Forward  Alt+Right',lambda:self.history(1));self.up=btn('up','Up  Alt+Up',self.parentFolder)
        for b in [self.back,self.next,self.up,btn('reload','Refresh  F5',self.refresh)]:l.addWidget(b)
        l.addSpacing(6)
        self.address=QStackedWidget();self.address.setFixedHeight(34)
        self.crumb,self.cl=row(False,0);self.crumb.setObjectName('crumb');self.crumb.mousePressEvent=lambda e:self.editPath()
        self.edit=QLineEdit();self.edit.returnPressed.connect(lambda:self.go(os.path.abspath(os.path.expanduser(self.edit.text()))));self.edit.editingFinished.connect(lambda:self.address.setCurrentIndex(0))
        self.address.addWidget(self.crumb);self.address.addWidget(self.edit);l.addWidget(self.address,3);l.addSpacing(6)
        self.search=QLineEdit();self.searchIconAction=self.search.addAction(ico('search','#9daabd'),QLineEdit.LeadingPosition);self.search.setClearButtonEnabled(True);self.search.setMinimumWidth(160)
        self.search.textChanged.connect(self.filter);l.addWidget(self.search,1)
        self.more=btn('more','Options',self.options);l.addWidget(self.more)
        l=strip('tools',46);self.tools=l.parentWidget()
        self.ops=[]
        for k,tip,fn,s in [('plus','Create folder  Ctrl+Shift+N',self.mkdir,'New folder'),('cut','Cut  Ctrl+X',lambda:self.copy(True),''),('copy','Copy  Ctrl+C',self.copy,''),('paste','Paste  Ctrl+V',self.paste,''),('trash','Move to Trash  Del',self.trash,'')]:
            b=btn(k,tip,fn,s);self.ops.append(b);l.addWidget(b)
        l.addStretch()
        self.calc=btn('calc','Calculate selected sizes (Ctrl+Shift+S)',self.calculate,'Calculate size');self.calc.hide()
        self.an=btn('scan','Analyze folder',self.analyze,'Analyze',accent);l.addWidget(self.an)
        self.sort=btn('sort','Sort',self.sortMenu,'Sort');l.addWidget(self.sort)
        self.details=btn('list','Details  Ctrl+Shift+6',lambda:self.view(False));self.grid=btn('grid','Icons  Ctrl+Shift+2',lambda:self.view(True))
        for b in (self.details,self.grid):b.setCheckable(True);l.addWidget(b)
        self.split=QSplitter();v.addWidget(self.split,1);v.removeWidget(self.tools)
        self.side,sl=row(True,5,11);self.side.setObjectName('side');self.materialRegions['sidebar']=self.side;self.side.setMinimumWidth(148);self.side.setMaximumWidth(340)
        self.split.addWidget(self.side)
        sl.addSpacing(4)
        self.pc=btn(PC,PC,lambda:self.go(PC),PC,accent);self.pc.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed);self.pc.setStyleSheet('text-align:left');self.pc.setCheckable(True);sl.addWidget(self.pc)
        sl.addSpacing(9);sl.addWidget(label('  Quick access',12,'#9ba9bd',True))
        self.pins=p=PinList(self);p.setDragDropMode(QAbstractItemView.InternalMove);p.setDefaultDropAction(Qt.MoveAction);p.setIconSize(QSize(19,19));p.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for path in prefs.get('pins',initial):self.pin(path,False)
        p.itemClicked.connect(lambda i:self.go(i.data(Qt.UserRole)));p.itemActivated.connect(lambda i:self.go(i.data(Qt.UserRole)) if i.data(Qt.UserRole)!=self.path else None)
        p.model().rowsMoved.connect(self.savePins);p.setContextMenuPolicy(Qt.CustomContextMenu);p.customContextMenuRequested.connect(self.pinMenu);sl.addWidget(p,1)
        self.binBtn=btn('trash','Open Recycle Bin',lambda:self.go(TRASH),'Recycle Bin');self.binBtn.setCheckable(True);self.binBtn.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed);self.binBtn.setStyleSheet('text-align:left');sl.addWidget(self.binBtn)
        settings=btn('settings','Open Cappy Files settings',self.settings,'Settings');settings.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed);settings.setStyleSheet('text-align:left');sl.addWidget(settings)
        self.mainPanel,mainLayout=row(True,0);self.split.addWidget(self.mainPanel);mainLayout.addWidget(self.tools)
        self.stack=QStackedWidget();mainLayout.addWidget(self.stack,1);self.split.setStretchFactor(1,1);self.split.setChildrenCollapsible(False);self.split.setSizes([prefs.get('width',203),920]);self.split.splitterMoved.connect(self.widthChanged)
        self.side.setVisible(prefs.get('side',True))
        self.home=QScrollArea();self.home.setWidgetResizable(True);self.stack.addWidget(self.home)
        self.table=a=FileTable(0,4);a.configureDrag(self);a.setHorizontalHeaderLabels(['Name','Date modified','Type','Size']);a.verticalHeader().hide();a.verticalHeader().setDefaultSectionSize(36);a.setShowGrid(False);a.setSelectionBehavior(QAbstractItemView.SelectRows);a.setIconSize(QSize(22,22));a.setWordWrap(False)
        a.setMouseTracking(True);a.viewport().setMouseTracking(True);a.cellEntered.connect(lambda r,c:a.viewport().setCursor(Qt.PointingHandCursor if c==3 and a.item(r,c) and a.item(r,c).data(Qt.UserRole) else Qt.ArrowCursor));a.setItemDelegateForColumn(3,SizeDelegate(self,a));h=a.horizontalHeader();h.setSectionResizeMode(0,QHeaderView.Stretch);h.setSectionsMovable(True);h.setMinimumSectionSize(86);h.sectionClicked.connect(self.order)
        for i,x in enumerate([0,183,154,112]):
            if i:a.setColumnWidth(i,x)
            a.horizontalHeaderItem(i).setTextAlignment((Qt.AlignRight if i==3 else Qt.AlignLeft)|Qt.AlignVCenter)
        if 'header' in prefs:h.restoreState(QByteArray.fromHex(prefs['header'].encode()))
        h.sectionMoved.connect(self.headerSave);h.sectionResized.connect(self.headerSave);h.setContextMenuPolicy(Qt.CustomContextMenu);h.customContextMenuRequested.connect(self.columns)
        self.icons=g=FileGrid();g.configureDrag(self);g.setViewMode(QListView.IconMode);g.setMovement(QListView.Static);g.setResizeMode(QListView.Adjust);g.setIconSize(QSize(55,55));g.setGridSize(QSize(134,108));g.setWordWrap(True)
        for w in [a,g]:
            w.setEditTriggers(QAbstractItemView.NoEditTriggers);w.setSelectionMode(QAbstractItemView.ExtendedSelection);w.setContextMenuPolicy(Qt.CustomContextMenu);w.customContextMenuRequested.connect(self.context);w.itemDoubleClicked.connect(lambda *_:self.open());w.itemSelectionChanged.connect(self.status);self.stack.addWidget(w)
        self.report=QScrollArea();self.report.setWidgetResizable(True);self.stack.addWidget(self.report)
        self.binPage,self.binLayout=row(True,12,20);self.binTable=QTableWidget(0,4);self.binTable.setHorizontalHeaderLabels(['Name','Original location','Deleted','Size']);self.binTable.setEditTriggers(QAbstractItemView.NoEditTriggers);self.binTable.setSelectionBehavior(QAbstractItemView.SelectRows);self.binTable.setSelectionMode(QAbstractItemView.ExtendedSelection);self.binTable.verticalHeader().hide();self.binTable.verticalHeader().setDefaultSectionSize(38);self.binTable.setShowGrid(False)
        bh=self.binTable.horizontalHeader();bh.setSectionResizeMode(0,QHeaderView.Stretch);bh.setSectionResizeMode(1,QHeaderView.Stretch);self.binTable.setColumnWidth(2,157);self.binTable.setColumnWidth(3,100)
        head,hl=row();hl.addWidget(label('Recycle Bin',23,bold=True));hl.addStretch();hl.addWidget(btn('reload','Restore selected',lambda:self.binAction('restore'),'Restore'));hl.addWidget(btn('folder','Restore to a different folder',lambda:self.binAction('restoreTo'),'Restore to…'));self.binLayout.addWidget(head)
        self.binLayout.addWidget(label('Items can be restored. Permanent deletion is disabled in Cappy Files.',12,'#9ba9bd'))
        self.binEmpty=label('Nothing in the Recycle Bin',16,'#9ba9bd');self.binEmpty.setAlignment(Qt.AlignCenter);self.binLayout.addWidget(self.binEmpty,1);self.binLayout.addWidget(self.binTable,1)
        self.binTable.setContextMenuPolicy(Qt.CustomContextMenu);self.binTable.customContextMenuRequested.connect(lambda _:menu(self.binTable,[('Restore to original location',lambda:self.binAction('restore')),('Restore to another folder…',lambda:self.binAction('restoreTo'))],QCursor.pos()))
        self.stack.addWidget(self.binPage)
        footer,fl=row(False,6,0);footer.setObjectName('statusbar');self.materialRegions['status']=footer;footer.setFixedHeight(30)
        self.statusbar=label('',12,'#aab8cb');self.statusbar.setObjectName('statusbar');self.statusbar.setContentsMargins(16,0,0,0);fl.addWidget(self.statusbar,1)
        self.transferCancelBtn=btn('close','Cancel current transfer',self.cancelTransfer,'Cancel transfer');self.transferCancelBtn.hide();fl.addWidget(self.transferCancelBtn);v.addWidget(footer)
        for key,fn in [('Ctrl+T',lambda:self.new(PC)),('Ctrl+W',lambda:self.closeTab(t.currentIndex())),('Ctrl+Tab',lambda:t.setCurrentIndex((t.currentIndex()+1)%t.count())),('Alt+Left',lambda:self.history(-1)),('Alt+Right',lambda:self.history(1)),('Alt+Up',self.parentFolder),('Ctrl+L',self.editPath),('Ctrl+F',self.search.setFocus),('F5',self.refresh),('Ctrl+H',self.hidden),('Escape',self.escape),('Ctrl+Shift+S',self.calculate),('Ctrl+,',self.settings),('Ctrl+Shift+6',lambda:self.view(False)),('Ctrl+Shift+2',lambda:self.view(True))]:
            QShortcut(QKeySequence(key),self,activated=fn)
        for w in (a,g):
            for key,fn in [('Return',self.open),('F2',self.rename),('Delete',self.trash),('Ctrl+C',self.copy),('Ctrl+X',lambda:self.copy(True)),('Ctrl+V',self.paste),('Ctrl+Shift+N',self.mkdir)]:
                q=QShortcut(QKeySequence(key),w,activated=fn);q.setContext(Qt.WidgetShortcut)
        self.new(startup_folder());self.retheme(rebuild=False)
        QApplication.instance().styleHints().colorSchemeChanged.connect(self.systemThemeChanged)
        QTimer.singleShot(0,self.syncMaterial)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.Antialiasing)
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(),Qt.transparent)
        glass=theme_name=='Liquid Glass';profile=appearance_profile();radius=0 if self.isMaximized() else profile['windowRadius']
        shape=QPainterPath();shape.addRoundedRect(QRectF(self.rect()),radius,radius)
        painter.setClipPath(shape)
        painter.fillRect(self.rect(),material_color('main',profile) if glass else QColor(theme_colors[0]))
        # Source replacement, rather than SourceOver, gives each region its own true alpha.
        for surface,w in self.materialRegions.items():
            if w.isVisibleTo(self):
                rect=QRect(w.mapTo(self,QPoint(0,0)),w.size())
                painter.fillRect(rect,material_color(surface,profile) if glass else QColor(theme_colors[{'title':1,'navigation':2,'commands':3,'sidebar':3}.get(surface,0)]))
        painter.setClipping(False)
        if radius:
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
            rim=QColor(surface_ink('main'));rim.setAlpha(round(255*profile['rim']/100) if glass else 24)
            painter.setBrush(Qt.NoBrush);painter.setPen(QPen(rim,1))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),radius,radius)
        painter.end()
    def syncMaterial(self):
        self.update()
        profile=appearance_profile()
        self.blurActive=sync_blur(self,theme_name=='Liquid Glass' and profile['blur'],0 if self.isMaximized() else profile['windowRadius'],self.blurActive)
    def applyLayout(self):
        profile=appearance_profile()
        self.table.verticalHeader().setDefaultSectionSize(profile['rowHeight'])
        self.binTable.verticalHeader().setDefaultSectionSize(profile['rowHeight']+2)
        dim=profile['iconSize'];self.table.setIconSize(QSize(dim,dim));self.binTable.setIconSize(QSize(dim,dim));self.pins.setIconSize(QSize(max(16,dim-3),max(16,dim-3)))
        self.icons.setIconSize(QSize(dim+33,dim+33));self.icons.setGridSize(QSize(max(134,dim+85),max(108,dim+62)))
        self.tabs.setIconSize(QSize(max(16,dim-4),max(16,dim-4)))
        for i in range(self.pins.count()):self.pins.item(i).setSizeHint(QSize(0,profile['sideRowHeight']))
    def showEvent(self,event):
        super().showEvent(event);[QTimer.singleShot(d,self.syncMaterial) for d in (0,50,200,600)]
    def systemThemeChanged(self,*args):
        if appearance_value('theme')=='System':apply_theme(QApplication.instance());self.retheme()
    def toggleMax(self):
        if self.isMaximized():self.showNormal()
        else:self.showMaximized()
    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange and hasattr(self,'maxBtn'):
            self.maxBtn.setIcon(ico('restore' if self.isMaximized() else 'max'));QTimer.singleShot(0,self.syncMaterial)
    def eventFilter(self,obj,e):
        if hasattr(self,'materialRegions') and obj in self.materialRegions.values() and e.type() in (QEvent.Move,QEvent.Resize,QEvent.Show,QEvent.Hide):self.update()
        if hasattr(self,'table') and obj is self.table.viewport() and e.type()==QEvent.Leave:obj.unsetCursor()
        if isinstance(obj,QWidget) and obj.window()==self and not self.isMaximized() and e.type()==QEvent.MouseButtonPress and e.button()==Qt.LeftButton:
            pos=self.mapFromGlobal(e.globalPosition().toPoint());edges=Qt.Edge(0);m=5
            if pos.x()<m:edges|=Qt.LeftEdge
            elif pos.x()>=self.width()-m:edges|=Qt.RightEdge
            if pos.y()<m:edges|=Qt.TopEdge
            elif pos.y()>=self.height()-m:edges|=Qt.BottomEdge
            if edges and self.windowHandle() and self.windowHandle().startSystemResize(edges):return True
        return super().eventFilter(obj,e)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'cl'):self.crumbs()
        QTimer.singleShot(0,self.syncMaterial)
    def widthChanged(self,*args):prefs['width']=self.side.width();save();self.update()
    def headerSave(self,*args):
        if getattr(self,'lastHeader',None)==bytes(self.table.horizontalHeader().saveState()):return
        self.lastHeader=bytes(self.table.horizontalHeader().saveState())
        prefs['header']=bytes(self.table.horizontalHeader().saveState().toHex()).decode();save()
    def columns(self,pos):
        h=self.table.horizontalHeader()
        def flip(i):self.table.setColumnHidden(i,not self.table.isColumnHidden(i));self.headerSave()
        menu(h,[(self.table.horizontalHeaderItem(i).text(),lambda i=i:flip(i),not self.table.isColumnHidden(i)) for i in range(1,4)],h.mapToGlobal(pos))
    def pin(self,path,persist=True):
        if path in (PC,TRASH) or path in self.pinPaths():return
        n=title(path);i=QListWidgetItem(content_icon(n,ico(n,colors[places.index(n)] if n in places else accent)),n);i.setData(Qt.UserRole,path);i.setToolTip(path);i.setSizeHint(QSize(0,appearance_profile()['sideRowHeight']));self.pins.addItem(i)
        if persist:self.savePins()
    def pinPaths(self):return [self.pins.item(i).data(Qt.UserRole) for i in range(self.pins.count())]
    def savePins(self,*args):
        prefs['pins']=self.pinPaths();save()
        if self.path==PC and hasattr(self,'home') and not self.analysis:QTimer.singleShot(0,self.refresh)
    def pinMenu(self,pos):
        i=self.pins.itemAt(pos)
        if i:
            path=i.data(Qt.UserRole)
            menu(self.pins,[('Open in new tab',lambda:self.new(path)),('Unpin from Quick access',lambda:(self.pins.takeItem(self.pins.row(i)),self.savePins()))],QCursor.pos())
    def toggleSide(self):
        prefs['side']=self.side.isHidden();self.side.setVisible(prefs['side']);save();QTimer.singleShot(0,self.update)
    def options(self):
        def reset():
            self.pins.clear()
            for x in initial:self.pin(x,False)
            self.savePins()
        items=[('Settings…',self.settings),None,('Navigation pane',self.toggleSide,not self.side.isHidden()),('Show hidden files   Ctrl+H',self.hidden,prefs.get('hidden',False)),('Restore default shortcuts',reset)]
        if self.path not in (PC,TRASH):items+= [None,('Pin current folder',lambda:self.pin(self.path)),('Copy path',lambda:QApplication.clipboard().setText(self.path))]
        elif self.path==PC:items+=[('Show folders',lambda:self.section('folders'),prefs.get('folders',True)),('Show drives',lambda:self.section('drives'),prefs.get('drives',True)),('Drives first',lambda:self.section('first'),prefs.get('first',False))]
        menu(self.more,items)
    def section(self,k):
        prefs[k]=not prefs.get(k,k!='first')
        if not prefs.get('folders',True) and not prefs.get('drives',True):prefs['folders' if k=='drives' else 'drives']=True
        save();self.refresh()
    def hidden(self):prefs['hidden']=not prefs.get('hidden',False);save();self.refresh()
    def new(self,path):
        t=self.tabs;t.blockSignals(True);i=t.addTab(tab_icon(path),title(path));t.setTabData(i,([path],0))
        close=btn('close','Close tab',lambda:self.closeTab(t.tabAt(close.mapTo(t,close.rect().center()))))
        close.setIconSize(QSize(14,14));close.setFixedSize(24,24);close.setStyleSheet('padding:1px')
        t.setTabButton(i,QTabBar.RightSide,close);t.blockSignals(False)
        if t.currentIndex()==i:self.activate(i)
        else:t.setCurrentIndex(i)
    def closeTab(self,i):
        if i<0:return
        if self.tabs.count()==1:self.close()
        else:self.tabs.removeTab(i)
    def activate(self,i):
        if i<0:return
        paths,j=self.tabs.tabData(i);self.path=paths[j];
        if self.path not in (PC,TRASH) and os.path.isdir(self.path):prefs['lastFolder']=self.path
        self.back.setEnabled(j>0);self.next.setEnabled(j<len(paths)-1);self.up.setEnabled(self.path!=PC)
        self.tabs.setTabText(i,self.fontMetrics().elidedText(title(self.path),Qt.ElideRight,135).replace('&','&&'));self.tabs.setTabIcon(i,tab_icon(self.path,True));self.tabs.setTabToolTip(i,self.path)
        for tab in range(self.tabs.count()):
            if tab!=i:
                history,index=self.tabs.tabData(tab);self.tabs.setTabIcon(tab,tab_icon(history[index],False))
        self.search.blockSignals(True);self.search.clear();self.search.blockSignals(False);self.refresh()
    def history(self,d):
        if self.analysis:self.refresh();return
        i=self.tabs.currentIndex();paths,j=self.tabs.tabData(i)
        if 0<=j+d<len(paths):self.tabs.setTabData(i,(paths,j+d));self.activate(i)
    def go(self,p):
        if p not in (PC,TRASH) and not os.path.isdir(p):self.error('Folder unavailable: '+p);return
        i=self.tabs.currentIndex();paths,j=self.tabs.tabData(i)
        if p!=self.path:self.tabs.setTabData(i,(paths[:j+1]+[p],j+1))
        self.activate(i)
    def parentFolder(self):
        if self.path!=PC:self.go(PC if self.path in ['/',H,TRASH] else os.path.dirname(self.path))
    def escape(self):
        if self.analysis:self.refresh()
        else:self.address.setCurrentIndex(0);self.search.clear();self.stack.currentWidget().setFocus()
    def editPath(self):
        self.address.setCurrentIndex(1);self.edit.setText('' if self.path==PC else self.path);self.edit.setFocus();self.edit.selectAll()
    def crumbs(self):
        self.address.setCurrentIndex(0)
        while self.cl.count():
            w=self.cl.takeAt(0).widget()
            if w:w.hide();w.deleteLater()
        p=self.path;parts=[]
        while p not in [PC,TRASH,H,'/'] and len(parts)<(1 if self.width()<1030 else 3):parts.insert(0,p);p=os.path.dirname(p)
        parts.insert(0,p)
        for i,p in enumerate(parts):
            if i:self.cl.addWidget(btn('arrow','Edit path',self.editPath))
            s=QFontMetrics(self.font()).elidedText(title(p),Qt.ElideMiddle,112 if p==self.path else 74)
            self.cl.addWidget(btn(None if i else PC if p==PC else 'Home' if p==H else 'folder',p,lambda p=p:self.go(p),s,accent))
        self.cl.addStretch()
    def refresh(self):
        self.stop.set();self.token+=1;self.sizeStop.set();self.sizeToken+=1;self.calculating.clear();self.calc.setEnabled(True);self.analysis=False;pc=self.path==PC;isbin=self.path==TRASH;self.crumbs();self.binBtn.setChecked(isbin)
        self.pc.setChecked(pc);pins=self.pinPaths();self.pins.setCurrentRow(pins.index(self.path) if self.path in pins else -1)
        self.back.setEnabled(self.tabs.tabData(self.tabs.currentIndex())[1]>0)
        self.search.setEnabled(True);self.search.setPlaceholderText('Search '+title(self.path))
        for b in self.ops+[self.details,self.grid,self.sort]:b.setVisible(not pc)
        self.tools.setVisible(not pc and not isbin);self.an.setVisible(not pc and not isbin);self.calc.hide()
        if pc:self.dashboard()
        elif isbin:self.loadBin()
        else:self.files()
        self.filter()
    def page(self,area):
        w,l=row(True,14,28);l.setSizeConstraint(QLayout.SetMinimumSize);area.setWidget(w);self.stack.setCurrentWidget(area);return l
    def dashboard(self):
        l=self.page(self.home);hero,h=row(False,10,0);hero.setObjectName('hero');h.addWidget(label(PC,25,bold=True),1);l.addWidget(hero);self.cards=[]
        for section in (['drives','folders'] if prefs.get('first') else ['folders','drives']):
            if not prefs.get(section,True):continue
            l.addSpacing(5);l.addWidget(label('Folders' if section=='folders' else 'Devices and drives',15,bold=True))
            grid=QGridLayout();grid.setSpacing(10);l.addLayout(grid)
            folders=section=='folders'
            volumes=[] if folders else windows_volumes()
            mounted={v['mount'] for v in volumes if v['mount']}
            data=[(p,title(p),0,0) for p in self.pinPaths() if p!=H] if folders else [x for x in drives() if x[0] not in mounted]
            if not folders:
                for vol in volumes:
                    p=vol['mount']
                    if p:
                        storage=QStorageInfo(p);data.append((p,vol['name'],storage.bytesTotal() or vol['total'],storage.bytesAvailable()))
                    else:data.append((vol['device'],vol['name'],vol['total'],-1))
            by_device={v['device']:v for v in volumes}
            cols=3 if folders else min(2,max(1,len(data)))
            for j in range(cols):grid.setColumnStretch(j,1)
            for i,(p,n,total,free) in enumerate(data):
                card=DashboardCard(self,p,by_device.get(p),folders);x=QHBoxLayout(card);x.setContentsMargins(12,12,12,12);x.setSpacing(14);card.setObjectName('folderTile' if folders else 'driveTile');card.setToolTip(p);card.setFixedHeight(80 if folders else 108)
                card.setContextMenuPolicy(Qt.CustomContextMenu);card.customContextMenuRequested.connect(lambda pos,p=p,vol=by_device.get(p):menu(self.home,[('Unlock and mount' if vol['locked'] else 'Mount read-only',lambda:self.mountWindows(vol))] if vol else [('Open in new tab',lambda:self.new(p)),('Analyze storage',lambda:self.analyze(p))],QCursor.pos()))
                im=QLabel();im.setObjectName('dashboardFolderIcon' if folders else 'dashboardDriveIcon');im.setPixmap((content_icon('tile'+n) if n in places else content_icon('gold')).pixmap(52,52) if folders else ico('disk',surface_accent('main','card')).pixmap(44,44));x.addWidget(im)
                w,y=row(True,6);x.addWidget(w,1)
                name=label(n,14,bold=True);name.setWordWrap(True);name.setToolTip(n);name.setMinimumWidth(0);name.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred);y.addWidget(name)
                if free<0:
                    vol=by_device[p];y.addWidget(label(('BitLocker locked' if vol['locked'] else 'Not mounted')+'  ·  '+size(total),12,'#9ba9bd'))
                    x.addWidget(btn('lock' if vol['locked'] else 'mount','Unlock and mount read-only' if vol['locked'] else 'Mount read-only',lambda v=vol:self.mountWindows(v),color=accent))
                elif total>0:
                    meter=QProgressBar();meter.setObjectName('storageMeter');meter.setProperty('lowSpace',free/total<=.1);meter.setRange(0,1000);meter.setValue(round(1000*min(1,max(0,1-free/total))));meter.setTextVisible(False);meter.setFixedHeight(7);y.addWidget(meter);y.addWidget(label(f'{size(free)} free of {size(total)}',12,'#b3c0d2'))
                    x.addWidget(btn('scan','Analyze '+n,lambda p=p:self.analyze(p),color=accent))
                grid.addWidget(card,i//cols,i%cols);self.cards.append((card,n))
                for child in card.findChildren(QLabel):
                    if child.property('tone') is not None:style_label(child)
        l.addStretch()
    def mountWindows(self,volume):
        if self.mountBusy:return
        secret=None
        if volume['locked']:
            secret,ok=QInputDialog.getText(self,'Unlock BitLocker','Enter your Windows recovery key or drive password. The drive will be mounted read-only.',QLineEdit.Password)
            if not ok or not secret:return
        self.mountBusy=True;self.statusbar.setText('Requesting read-only mount…')
        def run():
            try:self.mountBus.result.emit(0,(True,device_mount(volume,secret)))
            except Exception as exc:self.mountBus.result.emit(0,(False,str(exc)))
        threading.Thread(target=run,daemon=True).start()
    def mountResult(self,t,result):
        self.mountBusy=False
        ok,value=result
        if not ok:self.error('Unable to mount the Windows volume. '+value);self.refresh();return
        self.refresh();self.statusbar.setText('Mounted read-only: '+value)
    def state(self):return prefs.setdefault('views',{}).setdefault(self.path,[prefs.get('defaultView','details')=='icons',0,False])
    def view(self,icons):
        if self.path in (PC,TRASH) or self.analysis:return
        self.state()[0]=icons;save();self.refresh()
    def order(self,i):
        st=self.state();st[2]=not st[2] if st[1]==i else i in [1,3];st[1]=i;save();self.refresh()
    def sortMenu(self):
        menu(self.sort,[(n,lambda i=i:self.order(i),self.state()[1]==i) for i,n in enumerate(['Name','Date modified','Type','Size'])]+[None,('Reverse order',lambda:self.order(self.state()[1]))])
    def files(self):
        grid,col,rev=self.state();self.details.setChecked(not grid);self.grid.setChecked(grid)
        w=self.icons if grid else self.table;self.stack.setCurrentWidget(w);self.entries=[];err=''
        try:
            with os.scandir(self.path) as it:
                for e in it:
                    if e.name.startswith('.') and not prefs.get('hidden'):continue
                    try:st=e.stat(follow_symlinks=False);d=e.is_dir()
                    except OSError:continue
                    ext=os.path.splitext(e.name)[1][1:].upper()
                    typ='File folder' if d else 'Shortcut' if e.is_symlink() else ext+' file' if ext else 'File'
                    self.entries.append((e.name,st.st_mtime,typ,-1 if d else st.st_size))
        except OSError as e:err=str(e)
        self.entries.sort(key=lambda x:x[col].casefold() if col in (0,2) else self.calculated.get(os.path.join(self.path,x[0]),x[col]) if col==3 else x[col],reverse=rev);self.entries.sort(key=lambda x:x[3]>=0)
        w.blockSignals(True);w.setUpdatesEnabled(False)
        if grid:w.clear()
        else:
            w.clearContents();w.setRowCount(len(self.entries));h=w.horizontalHeader();h.setSortIndicator(col,Qt.DescendingOrder if rev else Qt.AscendingOrder);h.setSortIndicatorShown(True)
        for r,(name,ts,typ,n) in enumerate(self.entries):
            kind=(mimetypes.guess_type(name)[0] or 'text/plain').split('/')[0]
            icon=file_icon(name,n<0)
            if grid:
                item=QListWidgetItem(icon,name);item.setToolTip(name);item.setData(Qt.UserRole,os.path.join(self.path,name));w.addItem(item)
            else:
                for j,s in enumerate([name,time.strftime('%b %d, %Y  %H:%M',time.localtime(ts)),typ,(size(self.calculated[os.path.join(self.path,name)]) if os.path.join(self.path,name) in self.calculated else 'Calculate') if n<0 else size(n)]):
                    it=QTableWidgetItem(s);it.setToolTip(s)
                    if not j:it.setIcon(icon);it.setData(Qt.UserRole,os.path.join(self.path,name))
                    else:it.setForeground(QColor(themed_color('#bac5d6')))
                    if j==3:
                        it.setTextAlignment(Qt.AlignRight|Qt.AlignVCenter)
                        if n<0:
                            full=os.path.join(self.path,name);it.setData(Qt.UserRole,full);it.setToolTip('Click to calculate folder size' if full not in self.calculated else 'Click to recalculate folder size')
                    w.setItem(r,j,it)
        w.setUpdatesEnabled(True);w.blockSignals(False);self.err=err;w.setFocus()
    def filter(self,*args):
        q=self.search.text().casefold()
        if self.analysis:return
        if self.path==TRASH:
            self.visible=0
            for i,r in enumerate(self.binRecords):
                show=q in r[2].casefold();self.binTable.setRowHidden(i,not show);self.visible+=show
            self.statusbar.setText(f'{self.visible} deleted items');return
        if self.path==PC:
            for card,n in self.cards:card.setVisible(q in n.casefold())
            self.visible=sum(q in n.casefold() for card,n in self.cards)
        else:
            w=self.stack.currentWidget();self.visible=0
            for r,e in enumerate(self.entries):
                show=q in e[0].casefold();w.setRowHidden(r,not show);self.visible+=show
            if q:w.clearSelection()
        self.status()
    def selected(self):
        if self.analysis or self.path in (PC,TRASH):return []
        w=self.stack.currentWidget()
        items=w.selectedItems() if w is self.icons else [w.item(i.row(),0) for i in w.selectionModel().selectedRows() if not w.isRowHidden(i.row())]
        return list(dict.fromkeys(str(item.data(Qt.UserRole)) for item in items if item and item.data(Qt.UserRole) and (w is not self.icons or not item.isHidden())))
    def status(self):
        if self.analysis or self.path==TRASH:return
        n=len(self.selected());v=getattr(self,'visible',0)
        for i in [1,2,4]:self.ops[i].setEnabled(bool(n))
        if self.transferBusy:return
        s=f'{v:,} item'+('s' if v!=1 else '')+(f'     ·     {n} selected' if n else '')
        if not v:s='No results' if self.search.text() else 'This folder is empty'
        self.statusbar.setText((self.err if self.path not in (PC,TRASH) else '') or s)
    def error(self,msg):QMessageBox.warning(self,'Cappy Files',str(msg))
    def open(self):
        sel=self.selected()
        if not sel:return
        p=sel[0]
        if os.path.isdir(p):self.go(p)
        else:self.launch(p)
    def context(self,pos):
        view=self.stack.currentWidget();hit=view.indexAt(pos)
        if hit.isValid() and not view.selectionModel().isSelected(hit):
            view.selectionModel().select(hit,QItemSelectionModel.ClearAndSelect|QItemSelectionModel.Rows);view.setCurrentIndex(hit)
        sel=self.selected();items=[]
        if sel:
            p=sel[0];items=[('Open',self.open)]
            if os.path.isdir(p):items.extend([('Open in new tab',lambda:self.new(p)),('Pin to Quick access',lambda:self.pin(p)),('Analyze storage',lambda:self.analyze(p))])
            items.extend([('Calculate size',self.calculate),None,('Cut',lambda:self.copy(True)),('Copy',self.copy),('Rename',self.rename),('Move to Trash',self.trash),None])
        m=QMenu(self)
        for item in [*items,('Paste',self.paste),('New folder',self.mkdir)]:
            if not item:m.addSeparator();continue
            name,fn=item;act=m.addAction(name);act.triggered.connect(lambda checked=False,f=fn:f())
            if name=='Open' and sel and not os.path.isdir(sel[0]):
                self.openWith(m,sel[0])
        m.exec(QCursor.pos());m.deleteLater()
    def mkdir(self):self.change('')
    def rename(self):
        if len(self.selected())==1:self.change(self.selected()[0])
    def change(self,old):
        if self.transferBusy:self.error('Wait for the current transfer to finish.');return
        if self.path in (PC,TRASH) or self.analysis:return
        try:
            if old:old=protected_mutation(old);expected=file_identity(os.lstat(old))
            parent=destination_folder(self.path)
        except (OSError,ValueError) as exc:self.error(exc);return
        name,ok=QInputDialog.getText(self,'Rename' if old else 'New folder','Name',text=os.path.basename(old))
        if not ok:return
        if not name or '/' in name or '\x00' in name or name in ('.','..'):self.error('Enter a valid name.');return
        dest=os.path.join(parent,name)
        try:
            if old:
                if old==dest:return
                no_clobber_rename(old,dest,expected)
            else:os.mkdir(dest)
            self.refresh()
        except OSError as e:self.error(e)
    def copy(self,cut=False):
        sel=self.selected()
        if not sel:return
        m=QMimeData();m.setUrls([QUrl.fromLocalFile(p) for p in sel]);self.cutState=None
        if cut:
            try:
                for path in sel:protected_mutation(path)
                token=secrets.token_hex(16);self.cutState=(token,self.snapshotPaths(sel));m.setData('application/x-cappy-cut',token.encode())
            except (OSError,ValueError) as exc:self.error(exc);return
        QApplication.clipboard().setMimeData(m);self.statusbar.setText(f'{len(sel)} item(s) '+('ready to move' if cut else 'copied to clipboard'))
    def paste(self):
        if self.path in (PC,TRASH) or self.analysis:return
        mime=QApplication.clipboard().mimeData();paths=self.dragPaths(mime)
        if not paths:return
        token=bytes(mime.data('application/x-cappy-cut')).decode(errors='ignore')
        cut=bool(self.cutState and token==self.cutState[0]);self.beginTransfer(paths,self.path,'move' if cut else 'copy',dict(self.cutState[1]) if cut else None,token if cut else None)
    def trash(self):
        if self.transferBusy:self.error('Wait for the current transfer to finish.');return
        sel=self.selected()
        if not sel:return
        try:
            paths=[protected_mutation(p) for p in sel];identities=self.snapshotPaths(paths)
        except (OSError,ValueError) as exc:self.error(exc);return
        if QMessageBox.question(self,'Move to Trash?',f'Move {len(paths)} selected item(s) to the Recycle Bin? You can restore them later.',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Yes:return
        for path in paths:
            try:
                if file_identity(os.lstat(path))!=identities[path]:raise OSError('The selected file changed.')
                if Gio:
                    if not Gio.File.new_for_path(path).trash(None):raise OSError('Could not move to Trash. The original was not deliberately deleted.')
                elif not QFile.moveToTrash(path)[0]:raise OSError('Could not move to Trash. No permanent-delete fallback is available.')
            except Exception as e:self.error(f'{path}: {e}');break
        self.refresh()
    def dragPaths(self,mime):
        if not mime or not mime.hasUrls():return []
        paths=[]
        for u in mime.urls():
            if not u.isLocalFile() or u.host() not in ('','localhost'):return []
            path=u.toLocalFile()
            if not os.path.isabs(path) or not os.path.lexists(path):return []
            paths.append(path)
        return list(dict.fromkeys(paths))
    def snapshotPaths(self,paths):
        return {stable_path(p):file_identity(os.lstat(stable_path(p))) for p in paths}
    def startFileDrag(self,source,paths):
        if not paths or self.transferBusy:return
        try:identities=self.snapshotPaths(paths)
        except (OSError,ValueError) as e:self.error(e);return
        token=secrets.token_hex(16);mime=QMimeData();mime.setUrls([QUrl.fromLocalFile(p) for p in paths]);mime.setData('application/x-cappy-drag',token.encode())
        self.dragState=(token,identities);drag=QDrag(source);drag.setMimeData(mime)
        icon=file_icon(paths[0],os.path.isdir(paths[0])).pixmap(40,40);drag.setPixmap(icon);drag.setHotSpot(QPoint(9,9))
        try:drag.exec(Qt.CopyAction,Qt.CopyAction)
        finally:self.dragState=None
    def acceptFileDrag(self,e,destination):
        if self.transferBusy or not destination or destination in (PC,TRASH) or not e.possibleActions()&Qt.CopyAction or not self.dragPaths(e.mimeData()) or not os.path.isdir(destination) or not os.access(destination,os.W_OK):
            e.ignore();return False
        e.setDropAction(Qt.CopyAction);e.accept();return True
    def receiveFileDrop(self,e,destination):
        if not self.acceptFileDrag(e,destination):return
        paths=self.dragPaths(e.mimeData());token=bytes(e.mimeData().data('application/x-cappy-drag')).decode(errors='ignore')
        internal=bool(self.dragState and e.source() is not None and token==self.dragState[0]);identities=dict(self.dragState[1]) if internal else None
        mode='move' if internal and e.modifiers()&Qt.ShiftModifier else 'ask' if internal and prefs.get('dropMode','copy')=='ask' else 'copy'
        # The drag protocol always returns Copy. Only our explicitly confirmed backend can move.
        e.setDropAction(Qt.CopyAction);e.accept()
        QTimer.singleShot(0,lambda:self.beginTransfer(paths,destination,mode,identities))
    def beginTransfer(self,paths,destination,mode='copy',identities=None,cut_token=None):
        if self.transferBusy:self.error('Wait for the current transfer to finish.');return
        if mode=='ask':
            dialog=QMessageBox(self);dialog.setWindowTitle('Transfer files');dialog.setText(f'Transfer {len(paths)} item(s) to:\n{destination}')
            cp=dialog.addButton('Copy',QMessageBox.AcceptRole);mv=dialog.addButton('Move…',QMessageBox.ActionRole);dialog.addButton(QMessageBox.Cancel);dialog.setDefaultButton(cp);dialog.exec()
            if dialog.clickedButton() is cp:mode='copy'
            elif dialog.clickedButton() is mv:mode='move'
            else:return
        move=mode=='move'
        try:plan=transfer_plan(paths,destination,move,identities)
        except (OSError,ValueError) as exc:self.error(exc);return
        if move:
            names='\n'.join(os.path.basename(source) for source,_,_,_ in plan[:5])
            if len(plan)>5:names+=f'\n…and {len(plan)-5} more'
            if QMessageBox.question(self,'Move files?',f'Move {len(plan)} item(s) to:\n{destination}\n\n{names}\n\nExisting files will never be replaced. Only same-filesystem moves are allowed.',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Yes:return
        self.transferBusy=True;self.transferStop=threading.Event();self.transferCancelBtn.show();self.transferCancelBtn.setEnabled(True)
        self.transferCutToken=cut_token;self.transferMode='move' if move else 'copy';self.statusbar.setText('Starting transfer…')
        stop=self.transferStop
        def run():
            result=run_transfer(plan,move,stop,lambda message:self.transferBus.progress.emit(0,message))
            self.transferBus.result.emit(0,result)
        threading.Thread(target=run,daemon=True).start()
    def cancelTransfer(self):
        if self.transferBusy:self.transferStop.set();self.transferCancelBtn.setEnabled(False);self.statusbar.setText('Cancelling safely…')
    def transferProgress(self,token,message):
        if self.transferBusy and not self.transferStop.is_set():self.statusbar.setText(message)
    def transferFinished(self,token,result):
        self.transferBusy=False;self.transferCancelBtn.hide();self.transferCancelBtn.setEnabled(True)
        completed=len(result.get('completed',[]));total=result.get('total',0);mode=self.transferMode
        if mode=='move' and completed==total and self.transferCutToken:
            mime=QApplication.clipboard().mimeData()
            if mime and bytes(mime.data('application/x-cappy-cut')).decode(errors='ignore')==self.transferCutToken:QApplication.clipboard().clear();self.cutState=None
        self.transferCutToken=None
        if not self.analysis:self.refresh()
        if mode=='restore':verb='Restored'
        else:verb='Moved' if mode=='move' else 'Copied'
        message=f'{verb} {completed} of {total} item(s)'
        if result.get('retained'):message+=f' · {result["retained"]} original Trash item(s) retained'
        if result.get('cancelled'):message+=' · Cancelled'
        if result.get('error'):
            message+=' · Stopped safely';self.error(message+'\n\n'+result['error']+'\n\nUnprocessed originals were left in place.')
        self.statusbar.setText(message)
    def analyze(self,path=None,force=False):
        path=path or self.path
        if path in (PC,TRASH):return
        self.sizeStop.set();self.sizeToken+=1;self.stop.set();self.stop=threading.Event();self.token+=1;self.analysis=True;self.target=path;self.scanData=None;self.lastRender=0.;self.calculating.clear()
        self.tools.hide();self.back.setEnabled(True);self.search.setEnabled(False)
        for b in self.ops+[self.sort,self.grid,self.details,self.an,self.calc]:b.hide()
        l=self.page(self.report);l.addWidget(label('Storage analysis',24,bold=True));l.addWidget(label(path,14,accent))
        busy=QProgressBar();busy.setRange(0,0);busy.setFixedHeight(5);l.addWidget(busy);l.addWidget(btn(None,'Cancel',self.refresh,'Cancel scan'),0,Qt.AlignLeft);l.addStretch()
        self.statusbar.setText('Scanning…')
        cached=self.scanCache.get(path)
        if not force and cached and time.monotonic()-cached[0]<300:
            self.scanData=dict(cached[1],cached=True);self.renderReport()
        def run(tok,stop):
            try:scan(self.bus,tok,stop,path)
            except OSError as e:self.bus.result.emit(tok,str(e))
        threading.Thread(target=run,args=(self.token,self.stop),daemon=True).start()
    def progress(self,t,s):
        if t==self.token:self.statusbar.setText(s)
    def scanSnapshot(self,t,data):
        if t!=self.token or not self.analysis:return
        now=time.monotonic()
        if now-self.lastRender<1.5:return
        self.lastRender=now;self.scanData=data;self.renderReport()
    def results(self,t,data):
        if t!=self.token:return
        if isinstance(data,str):self.refresh();self.error(data);return
        self.scanCache[self.target]=(time.monotonic(),data);self.scanData=data;self.renderReport()
    def renderReport(self):
        data=self.scanData;groups=data['groups'];total=data['total'];count=data['count'];errors=data['errors']
        scroll=self.report.verticalScrollBar().value();l=self.page(self.report)
        w,x=row();x.addWidget(label('Storage analysis',24,bold=True));x.addStretch()
        if (not data.get('complete',True) or data.get('cached')) and not data.get('stopped'):x.addWidget(btn('close','Stop scanning',self.stopScan,'Stop'))
        x.addWidget(btn('reload','Rescan',lambda:self.analyze(self.target,True),'Rescan'));x.addWidget(btn('back','Back',self.refresh,'Done'));l.addWidget(w)
        state=('Scan stopped · partial results' if data.get('stopped') else 'Cached results · refreshing' if data.get('cached') else 'Scan complete' if data.get('complete',True) else 'Scanning · live partial results')
        l.addWidget(label(f'{state}   ·   {data.get("elapsed",0):.1f}s   ·   {data.get("engine","Python")} scanner',12,accent,True))
        path=label(self.target,13,accent);path.setWordWrap(True);l.addWidget(path)
        stats,st=row(False,12)
        for name,value in [('Scanned file size',size(total)),('Files',f'{count:,}'),('Allocated file blocks',size(data['allocated']))]:
            c,cl=row(True,5,15);c.setObjectName('card');cl.addWidget(label(name,12,'#9ba9bd'));cl.addWidget(label(value,24,bold=True));st.addWidget(c,1)
        l.addWidget(stats)
        caution=label(f'{errors:,} access errors · Totals are file sizes; Btrfs compression and shared extents can make them differ from actual disk usage.',12,'#9ba9bd');caution.setWordWrap(True);l.addWidget(caution)
        cat,cl=row(True,11,15);cat.setObjectName('card');cl.addWidget(label('File types',16,bold=True))
        # Real proportional segmented bar, drawn as a single widget to avoid oversized minimum widths.
        seg=SegmentBar(data['categories'],total);cl.addWidget(seg)
        g=QGridLayout();g.setVerticalSpacing(8);g.setHorizontalSpacing(14);g.setColumnStretch(1,1)
        for i,(k,n) in enumerate(data['categories']):
            g.setRowMinimumHeight(i,24)
            dot=QLabel();dot.setFixedSize(10,10);dot.setStyleSheet(f'background:{CATEGORY_COLORS[k]};border-radius:3px')
            g.addWidget(dot,i,0);g.addWidget(label(k,13),i,1);g.addWidget(label(f'{n/max(1,total):.1%}',12,'#9ba9bd'),i,2,Qt.AlignRight);g.addWidget(label(size(n),13,bold=True),i,3,Qt.AlignRight)
        if not data['categories']:cl.addWidget(label('No readable regular files found.',13,'#9ba9bd'))
        cl.addLayout(g);cat.setMinimumHeight(85+32*len(data['categories']));l.addWidget(cat)
        l.addSpacing(3);l.addWidget(label('Largest folders',17,bold=True))
        g=QGridLayout();g.setHorizontalSpacing(16);g.setVerticalSpacing(5);g.setColumnStretch(0,3);g.setColumnStretch(1,4)
        g.setRowMinimumHeight(0,26)
        for j,name in enumerate(['Folder','Share of scanned files','Percent','Size','']):
            g.addWidget(label(name,12,'#9daec5'),0,j,Qt.AlignRight if j in (2,3) else Qt.AlignLeft)
        for i,(name,n) in enumerate(groups[:100],1):
            g.setRowMinimumHeight(i,30)
            p=os.path.join(self.target,name);frac=n/max(1,total)
            if name!='Files in this folder' and os.path.isdir(p):
                b=btn('gold',p,lambda p=p:self.go(p),self.fontMetrics().elidedText(name,Qt.ElideMiddle,195));g.addWidget(btn('scan','Analyze subfolder',lambda p=p:self.analyze(p)),i,4)
            else:b=label(name)
            g.addWidget(b,i,0,Qt.AlignLeft);g.addWidget(bar(frac,colors[(i-1)%6]),i,1);g.addWidget(label(f'{frac:.1%}'),i,2,Qt.AlignRight);g.addWidget(label(size(n),bold=True),i,3,Qt.AlignRight)
        l.addLayout(g)
        note=label(f'{errors} access errors · {data["skipped"]} links or mount boundaries skipped. File types estimated by extensions and common game directories. Separate filesystems are excluded. Allocated blocks may include shared extents on Btrfs.',12,'#9ba9bd');note.setWordWrap(True);l.addWidget(note);l.addStretch()
        self.statusbar.setText(f'{size(total)} scanned   ·   {count:,} files'+('   ·   Still scanning' if not data.get('complete',True) else '')+('   ·   Largest 100 folders shown' if len(groups)>100 else ''))
        l.activate();self.report.widget().setMinimumHeight(l.minimumSize().height());QTimer.singleShot(0,lambda:self.report.verticalScrollBar().setValue(scroll))
    def stopScan(self):
        self.stop.set();self.token+=1
        if self.scanData:
            self.scanData=dict(self.scanData,complete=False,cached=False,stopped=True);self.renderReport()
        else:self.refresh()
    def calculate(self,chosen=None):
        if self.path in (PC,TRASH) or self.analysis:return
        if self.calculating:return
        chosen=chosen or self.selected() or [self.path];self.calculating=set(chosen);self.table.viewport().update();self.sizeStop.set();self.sizeStop=threading.Event();self.sizeToken+=1;token=self.sizeToken;stop=self.sizeStop
        self.calc.setEnabled(False);self.statusbar.setText('Calculating size… (navigate away to cancel)')
        def run():
            results=[];errors=0
            try:
                for path in chosen:
                    data=walk_usage(path,stop,lambda n,total:self.sizeBus.progress.emit(token,f'Calculating… {n:,} files · {size(total)}'),False)
                    if stop.is_set():return
                    results.append((path,data['total'],data['count'],data['errors']));errors+=data['errors']
                self.sizeBus.result.emit(token,(results,errors))
            except Exception as exc:
                if not stop.is_set():self.sizeBus.result.emit(token,str(exc))
        threading.Thread(target=run,daemon=True).start()
    def sizeProgress(self,t,msg):
        if t==self.sizeToken:self.statusbar.setText(msg)
    def sizeResult(self,t,result):
        if t!=self.sizeToken:return
        self.calc.setEnabled(True);self.calculating.clear();self.table.viewport().update()
        if isinstance(result,str):self.error(result);return
        records,errors=result
        for path,n,c,err in records:
            if os.path.isdir(path) and err==0:self.calculated[path]=n
        # Update only the affected cells; selection and scroll position stay put.
        for i,e in enumerate(self.entries):
            path=os.path.join(self.path,e[0])
            if path in self.calculated and self.table.item(i,3):
                self.table.item(i,3).setText(size(self.calculated[path]));self.table.item(i,3).setToolTip('Click to recalculate folder size')
        self.table.viewport().update()
        self.statusbar.setText(f'{len(records)} item(s)   ·   {size(sum(n for _,n,_,_ in records))}   ·   {sum(c for _,_,c,_ in records):,} files   ·   {errors} access errors')
    def launch(self,path,app=None):
        try:
            if Gio:
                f=Gio.File.new_for_path(path)
                if app:ok=app.launch([f],None)
                else:
                    content,default,_=mime_handlers(path)
                    if default:ok=default.launch([f],None)
                    elif path.lower().endswith('.appimage'):
                        self.chooseApp(path,content);return
                    else:ok=Gio.AppInfo.launch_default_for_uri(f.get_uri(),None)
                if not ok:raise OSError('The application did not start.')
            elif path.lower().endswith('.appimage'):
                # KDE/GNOME may not infer this type from the executable header;
                # query the explicit association instead.
                default=None
                for mime in ('application/vnd.appimage','application/x-iso9660-appimage','application/x-appimage'):
                    try:
                        result=subprocess.run(['xdg-mime','query','default',mime],capture_output=True,text=True,timeout=3)
                        if result.returncode==0 and result.stdout.strip():default=result.stdout.strip();break
                    except (OSError,subprocess.TimeoutExpired):break
                if not default or not QProcess.startDetached('gtk-launch',[default,QUrl.fromLocalFile(path).toEncoded().data().decode()])[0]:
                    raise OSError('No usable AppImage application association. Set an AppImage installer as your default application.')
            elif not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):raise OSError('No registered default application.')
        except Exception as e:self.error(e)
    def openWith(self,menu_,path):
        sub=menu_.addMenu('Open with')
        if Gio:
            content,default,apps=mime_handlers(path)
            unique=set()
            for app in ([default] if default else [])+apps:
                key=app.get_id() or app.get_name()
                if key in unique or (not (default and app.equal(default)) and not app.should_show()):continue
                unique.add(key);act=sub.addAction(app.get_display_name()+('  (default)' if default and app.equal(default) else ''));act.triggered.connect(lambda _=False,a=app:self.launch(path,a))
            if unique:sub.addSeparator()
            sub.addAction('Choose another application…',lambda:self.chooseApp(path,content))
        else:sub.addAction('Open with system default',lambda:self.launch(path))
    def chooseApp(self,path,content):
        dlg=QDialog(self);dlg.setWindowTitle('Open with');dlg.resize(440,500);l=QVBoxLayout(dlg);l.addWidget(label(os.path.basename(path),16,bold=True));ls=QListWidget();l.addWidget(ls)
        apps=sorted((a for a in Gio.AppInfo.get_all() if a.should_show() and (a.supports_files() or a.supports_uris())),key=lambda a:a.get_display_name().casefold())
        for a in apps:
            item=QListWidgetItem(a.get_display_name());ic=a.get_icon()
            if ic:
                q=QIcon.fromTheme(ic.to_string())
                if not q.isNull():item.setIcon(q)
            ls.addItem(item)
        if apps:ls.setCurrentRow(0)
        default=QCheckBox('Always use this application for this file type');l.addWidget(default)
        bb=QDialogButtonBox(QDialogButtonBox.Open|QDialogButtonBox.Cancel);l.addWidget(bb);bb.accepted.connect(dlg.accept);bb.rejected.connect(dlg.reject);ls.itemDoubleClicked.connect(dlg.accept)
        if dlg.exec() and 0<=ls.currentRow()<len(apps):
            a=apps[ls.currentRow()]
            try:
                if default.isChecked():a.set_as_default_for_type(content)
                self.launch(path,a)
            except Exception as e:self.error(e)
    def loadBin(self):
        self.binRecords=read_trash();self.stack.setCurrentWidget(self.binPage);w=self.binTable;w.clearContents();w.setRowCount(len(self.binRecords));self.binEmpty.setVisible(not self.binRecords);w.setVisible(bool(self.binRecords))
        for i,(data,info,orig,date,n) in enumerate(self.binRecords):
            for j,value in enumerate([os.path.basename(orig),os.path.dirname(orig),date,'—' if n<0 else size(n)]):
                it=QTableWidgetItem(value);it.setToolTip(value)
                if j==0:it.setIcon(file_icon(orig,n<0))
                if j==3:it.setTextAlignment(Qt.AlignRight|Qt.AlignVCenter)
                w.setItem(i,j,it)
        self.statusbar.setText(f'{len(self.binRecords)} deleted items')
    def binAction(self,kind):
        if kind not in ('restore','restoreTo'):self.error('Permanent deletion is disabled in Cappy Files.');return
        if self.transferBusy:self.error('Wait for the current transfer to finish.');return
        records=[self.binRecords[i.row()] for i in self.binTable.selectionModel().selectedRows() if not self.binTable.isRowHidden(i.row())]
        if not records:return
        destination=None
        if kind=='restoreTo':
            destination=QFileDialog.getExistingDirectory(self,'Restore files to folder',H)
            if not destination:return
        self.transferBusy=True;self.transferStop=threading.Event();self.transferCancelBtn.show();self.transferCancelBtn.setEnabled(True);self.transferMode='restore';self.transferCutToken=None;stop=self.transferStop
        def run():
            completed=[];retained=0;error='';cancelled=False
            for rec in records:
                try:
                    check_cancel(stop);self.transferBus.progress.emit(0,'Restoring '+os.path.basename(rec[2])+'…')
                    outcome=restore_record(rec,destination,stop)
                    if outcome=='copied':retained+=1
                    completed.append(rec)
                except TransferCancelled:cancelled=True;break
                except Exception as exc:error=str(exc);break
            self.transferBus.result.emit(0,{'completed':completed,'total':len(records),'error':error,'cancelled':cancelled,'retained':retained})
        threading.Thread(target=run,daemon=True).start()
    def settings(self):
        dlg=AppearanceDialog(self,'general');dlg.exec();dlg.deleteLater()
    def appearance(self):
        dlg=AppearanceDialog(self);dlg.exec();dlg.deleteLater()
    def retheme(self,rebuild=True):
        self.syncMaterial();self.applyLayout()
        for w in self.findChildren(QLabel):
            if w.property('tone') is not None:style_label(w)
            if w.objectName()=='dashboardDriveIcon':w.setPixmap(ico('disk',surface_accent('main','card')).pixmap(44,44))
        for b in self.findChildren(QToolButton):
            key=b.property('iconKey')
            if key:
                color=b.property('iconColor')
                if b.property('iconRole')=='foreground':color=surface_ink(widget_surface(b))
                elif b.property('iconRole')=='accent':color=surface_accent('main','card') if is_drive_card(b) else surface_accent(widget_surface(b))
                b.setIcon(ico(key,color))
        if hasattr(self,'searchIconAction'):self.searchIconAction.setIcon(ico('search',surface_ink('navigation',True)))
        for i in range(self.pins.count()):
            it=self.pins.item(i);n=it.text();it.setIcon(content_icon(n,ico(n,colors[places.index(n)] if n in places else surface_accent('sidebar'))))
        for i in range(self.tabs.count()):
            paths,idx=self.tabs.tabData(i);p=paths[idx];self.tabs.setTabIcon(i,tab_icon(p,i==self.tabs.currentIndex()))
        if rebuild:
            # Preserve navigation and ongoing analysis rather than refreshing/cancelling it.
            if self.analysis:
                if getattr(self,'scanData',None) is not None:self.renderReport()
            elif self.path==PC:self.dashboard();self.filter()
            elif self.path==TRASH:self.loadBin();self.filter()
            else:
                for i,e in enumerate(self.entries):
                    name,_,_,n=e;ic=file_icon(name,n<0)
                    item=self.table.item(i,0)
                    if item:item.setIcon(ic)
                    griditem=self.icons.item(i)
                    if griditem:griditem.setIcon(ic)
                self.table.viewport().update();self.icons.viewport().update()
        self.update()
    def closeEvent(self,e):
        if self.transferBusy:
            if QMessageBox.question(self,'Transfer in progress','Cancel the transfer safely before closing Cappy Files?',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)==QMessageBox.Yes:self.cancelTransfer()
            e.ignore();return
        self.stop.set();self.sizeStop.set();save()
        QApplication.instance().removeEventFilter(self);super().closeEvent(e)
class NumberControl(QWidget):
    """A precise editable number and a synchronized slider (no rounded preset steps)."""
    changed=Signal(float)
    def __init__(self,lo,hi,step=1,suffix='',name='',parent=None):
        super().__init__(parent);self.scale=10 if step<1 else 1
        l=QHBoxLayout(self);l.setContentsMargins(0,0,0,0);l.setSpacing(8)
        self.slider=QSlider(Qt.Horizontal);self.slider.setRange(round(lo*self.scale),round(hi*self.scale));self.slider.setAccessibleName(name+' slider');l.addWidget(self.slider,1)
        self.spin=QDoubleSpinBox() if self.scale>1 else QSpinBox()
        if self.scale>1:self.spin.setDecimals(1)
        self.spin.setRange(lo,hi);self.spin.setButtonSymbols(QAbstractSpinBox.NoButtons);self.spin.setSingleStep(step);self.spin.setSuffix(suffix);self.spin.setKeyboardTracking(False);self.spin.setAccessibleName(name);self.spin.setFixedWidth(92 if self.scale>1 else 83);l.addWidget(self.spin)
        self.slider.valueChanged.connect(self.fromSlider);self.spin.valueChanged.connect(self.fromSpin)
    def fromSlider(self,n):
        with QSignalBlocker(self.spin):self.spin.setValue(n/self.scale if self.scale>1 else n)
        self.changed.emit(n/self.scale)
    def fromSpin(self,n):
        with QSignalBlocker(self.slider):self.slider.setValue(round(n*self.scale))
        self.changed.emit(float(n))
    def setValue(self,n):
        with QSignalBlocker(self.slider),QSignalBlocker(self.spin):
            self.slider.setValue(round(n*self.scale));self.spin.setValue(n if self.scale>1 else round(n))
class TintControl(QWidget):
    changed=Signal(str)
    def __init__(self,name,parent=None):
        super().__init__(parent);self.value='#151618';self.name=name
        l=QHBoxLayout(self);l.setContentsMargins(0,0,0,0);l.setSpacing(6)
        self.swatch=QPushButton();self.swatch.setFixedSize(30,30);self.swatch.setAccessibleName(name+' color picker');self.swatch.setToolTip('Choose '+name.lower()+' color');l.addWidget(self.swatch)
        self.hex=QLineEdit();self.hex.setFixedWidth(92);self.hex.setMaxLength(7);self.hex.setAccessibleName(name+' hex color');self.hex.setValidator(QRegularExpressionValidator(QRegularExpression('#[0-9a-fA-F]{6}'),self.hex));l.addWidget(self.hex)
        self.hex.editingFinished.connect(self.fromText);self.swatch.clicked.connect(self.pick);self.setValue(self.value)
    def setValue(self,c):
        self.value=c
        with QSignalBlocker(self.hex):self.hex.setText(c.upper())
        self.swatch.setStyleSheet(f'QPushButton{{background:{c};border:1px solid #777b80;border-radius:6px;padding:0;}}QPushButton:hover{{border:2px solid #a3cbff;}}')
    def fromText(self):
        color=valid_color(self.hex.text(),self.value);changed=color!=self.value;self.setValue(color)
        if changed:self.changed.emit(color)
    def pick(self):
        color=QColorDialog.getColor(QColor(self.value),self,self.name+' color',QColorDialog.DontUseNativeDialog)
        if color.isValid():self.setValue(color.name());self.changed.emit(color.name())

def theme_thumbnail(name):
    pal=THEMES.get(name,THEMES['Graphite'])
    pix=QPixmap(116,54);pix.fill(Qt.transparent);p=QPainter(pix);p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(pal[6]),1));p.setBrush(QColor(pal[0]));p.drawRoundedRect(QRectF(1,1,114,52),6,6)
    p.setPen(Qt.NoPen);p.setBrush(QColor(pal[1]));p.drawRoundedRect(QRectF(2,2,112,11),5,5)
    p.setBrush(QColor(pal[3]));p.drawRect(QRectF(2,13,29,38))
    p.setBrush(QColor(pal[7]));p.drawRoundedRect(QRectF(5,17,23,8),3,3)
    p.setBrush(QColor(pal[6]));p.drawRoundedRect(QRectF(7,29,19,3),1.5,1.5);p.drawRoundedRect(QRectF(7,36,15,3),1.5,1.5)
    p.setBrush(QColor(pal[5]));p.drawRoundedRect(QRectF(37,19,33,26),4,4);p.drawRoundedRect(QRectF(76,19,33,26),4,4)
    p.setBrush(QColor(pal[10]));p.drawRoundedRect(QRectF(41,36,24,3),1.5,1.5);p.drawRoundedRect(QRectF(80,36,20,3),1.5,1.5)
    p.end();return QIcon(pix)

class SettingsGrip(QWidget):
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton and self.window().windowHandle():self.window().windowHandle().startSystemMove()

class AppearanceDialog(QDialog):
    """Settings with transactional appearance previews and user-level desktop integration."""
    def __init__(self,owner,initial='appearance'):
        super().__init__(owner)
        global APPEARANCE_DRAFT
        self.owner=owner;self.setWindowTitle('Settings');self.setWindowFlags(Qt.Dialog|Qt.FramelessWindowHint);self.setModal(True);self.setAttribute(Qt.WA_TranslucentBackground,True)
        available=owner.screen().availableGeometry();self.resize(min(870,available.width()-32),min(656,available.height()-40));self.setMinimumSize(680,480)
        saved=prefs.get('appearanceProfiles',{});saved=saved if isinstance(saved,dict) else {}
        custom=prefs.get('appearanceCustomProfiles',{});custom=custom if isinstance(custom,dict) else {}
        self.draft={'theme':prefs.get('theme','Midnight'),'icons':prefs.get('icons','Cappy'),'appearanceProfiles':copy.deepcopy(saved),'appearanceCustomProfiles':copy.deepcopy(custom)}
        if self.draft['theme'] not in ['System',*THEMES]:self.draft['theme']='Midnight'
        self.generalDefaults={'startup':'pc','defaultView':'details','hidden':False,'side':True,'folders':True,'drives':True,'first':False,'dropMode':'copy'}
        for key,value in self.generalDefaults.items():self.draft[key]=prefs.get(key,value)
        self.generalControls={}
        APPEARANCE_DRAFT=self.draft;self.ensure_profile()
        if match_preset(self.draft['theme'],self.current())=='custom':self.draft['appearanceCustomProfiles'][self.draft['theme']]=copy.deepcopy(self.current())
        self.previewTimer=QTimer(self);self.previewTimer.setSingleShot(True);self.previewTimer.setInterval(48);self.previewTimer.timeout.connect(self.preview)
        self.lastSignature=(tuple(theme_colors),self.draft['icons'],theme_name)
        self.materialControls={};self.numberControls={};self.glassOnly=[];self.advancedOpen=False
        root=QVBoxLayout(self);root.setContentsMargins(1,1,1,1);root.setSpacing(0)
        header=SettingsGrip();h=QHBoxLayout(header);h.setContentsMargins(20,12,12,10);h.setSpacing(10)
        h.addWidget(label('Settings',21,bold=True));h.addStretch();x=btn('close','Cancel settings changes',self.reject);x.setFixedSize(32,32);h.addWidget(x);root.addWidget(header)
        body,bl=row(False,0);root.addWidget(body,1)
        rail,rl=row(True,0,10);rail.setObjectName('settingsRail');rail.setFixedWidth(173);bl.addWidget(rail)
        self.sections=QListWidget();self.sections.setObjectName('appearanceSections');self.sections.setIconSize(QSize(18,18));self.sections.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.sections.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for title_,key in [('Appearance','settings'),('Materials','side'),('Components','grid'),('Layout','list'),('General','Home'),('File safety','lock')]:
            item=QListWidgetItem(ico(key),title_);item.setData(Qt.UserRole,key);item.setSizeHint(QSize(0,42));self.sections.addItem(item)
        rl.addWidget(self.sections)
        self.pages=QStackedWidget();bl.addWidget(self.pages,1)
        self.makeThemePage();self.makeMaterialsPage();self.makeComponentsPage();self.makeLayoutPage();self.makeGeneralPage();self.makeSafetyPage()
        rl.addWidget(self.advancedToggle);rl.addStretch(1)
        self.setAdvanced(False)
        foot,fl=row(False,8,12);foot.setObjectName('settingsFooter');root.addWidget(foot)
        self.restoreThemeBtn=QPushButton('Reset current theme');self.restoreThemeBtn.clicked.connect(self.resetTheme);fl.addWidget(self.restoreThemeBtn)
        fl.addStretch();cancel=QPushButton('Cancel');cancel.clicked.connect(self.reject);fl.addWidget(cancel)
        commit=QPushButton('Save changes');commit.setObjectName('settingsPrimary');commit.setDefault(False);commit.clicked.connect(self.accept);fl.addWidget(commit)
        fl.addWidget(QSizeGrip(self),0,Qt.AlignBottom)
        for button in self.findChildren(QPushButton):button.setAutoDefault(False)
        self.loadControls();self.sections.currentRowChanged.connect(self.changeSection);self.sections.setCurrentRow(4 if initial=='general' else 0)
        QTimer.singleShot(0,self.refreshLabels)
    def ensure_profile(self):
        key=self.draft['theme'];profiles=self.draft['appearanceProfiles'];profiles[key]=normalize_profile(key,profiles.get(key))
        return profiles[key]
    def current(self):return self.draft['appearanceProfiles'][self.draft['theme']]
    def page(self,title_,subtitle=None):
        area=QScrollArea();area.setWidgetResizable(True);area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.pages.addWidget(area)
        content,l=row(True,12,22);area.setWidget(content)
        l.addWidget(label(title_,20,bold=True))
        if subtitle:
            note=label(subtitle,12,'#9ba9bd');note.setWordWrap(True);l.addWidget(note)
        return content,l
    def section(self,l,title_):
        l.addSpacing(4);l.addWidget(label(title_,14,bold=True))
    def group(self,l):
        w,gl=row(True,9,12);w.setObjectName('settingGroup');l.addWidget(w);return w,gl
    def makeThemePage(self):
        _,l=self.page('Theme','Choose a theme, then a ready-to-use preset.')
        grid=QGridLayout();grid.setSpacing(8);l.addLayout(grid);self.tiles={}
        for i,key in enumerate(['System',*THEMES]):
            tile=QToolButton();tile.setObjectName('themePreviewTile');tile.setToolButtonStyle(Qt.ToolButtonTextUnderIcon);tile.setIcon(theme_thumbnail(key));tile.setIconSize(QSize(116,54));tile.setText(key);tile.setAccessibleName(key+' theme');tile.setCheckable(True);tile.setFixedHeight(88);tile.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
            tile.clicked.connect(lambda checked=False,k=key:self.setTheme(k));grid.addWidget(tile,i//4,i%4);self.tiles[key]=tile
        _,pl=self.group(l)
        presetRow,pr=row(False,10);pr.addWidget(label('Preset',14,bold=True),1)
        self.presetSelector=QComboBox();self.presetSelector.setAccessibleName('Appearance preset');self.presetSelector.setMinimumWidth(180);pr.addWidget(self.presetSelector)
        pl.addWidget(presetRow);self.presetDescription=label('',12,'#9ba9bd');self.presetDescription.setWordWrap(True);pl.addWidget(self.presetDescription)
        self.presetSelector.currentIndexChanged.connect(self.selectPreset)
        _,gl=self.group(l)
        self.accentRow,al=row(False,8);al.addWidget(label('Accent color',13),1);self.accentEditor=TintControl('Accent');al.addWidget(self.accentEditor);reset=QPushButton('Default');reset.clicked.connect(self.resetAccent);al.addWidget(reset);gl.addWidget(self.accentRow)
        self.accentEditor.changed.connect(lambda color:self.setValue('accent',color))
        iconsRow,il=row(False,8);il.addWidget(label('File and folder icons',13),1);self.iconChoice=QComboBox();self.iconChoice.setMinimumWidth(180);self.iconChoice.setAccessibleName('Icon pack')
        choices=['Cappy','System','Papirus','Papirus-Dark','Breeze','Adwaita','Tela','WhiteSur']
        for name in choices:
            self.iconChoice.addItem(name,name)
            if name not in ('Cappy','System') and not icon_available('breeze' if name=='Breeze' else name):
                item=self.iconChoice.model().item(self.iconChoice.count()-1);item.setEnabled(False);item.setToolTip('Icon theme not installed');self.iconChoice.setItemText(self.iconChoice.count()-1,name+' (not installed)')
        self.iconChoice.currentIndexChanged.connect(self.setIcons);il.addWidget(self.iconChoice);gl.addWidget(iconsRow)
        self.advancedToggle=btn('down','Show detailed appearance controls',lambda:self.setAdvanced(not self.advancedOpen),'Advanced')
        self.advancedToggle.setObjectName('advancedAppearance');self.advancedToggle.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed);self.advancedToggle.setFixedHeight(42);self.advancedToggle.setStyleSheet('text-align:left;padding:9px;')
        l.addStretch()
    def materialsTable(self,l,entries):
        frame,fl=self.group(l);grid=QGridLayout();grid.setContentsMargins(0,0,0,0);grid.setHorizontalSpacing(10);grid.setVerticalSpacing(8);fl.addLayout(grid)
        grid.setColumnStretch(1,1)
        for col,caption in enumerate(['Surface','Opacity','Tint','']):grid.addWidget(label(caption,12,'#9ba9bd',True),0,col)
        for i,(key,(name,_,_color)) in enumerate(entries.items(),1):
            lab=label(name,13);lab.setMinimumWidth(132);grid.addWidget(lab,i,0)
            num=NumberControl(0,100,.1,'%',name+' opacity');grid.addWidget(num,i,1)
            tint=TintControl(name);grid.addWidget(tint,i,2)
            reset=btn('reload','Reset '+name.lower(),lambda k=key:self.resetMaterial(k));reset.setFixedSize(28,30);grid.addWidget(reset,i,3)
            num.changed.connect(lambda value,k=key:self.setMaterial(k,'opacity',value));tint.changed.connect(lambda value,k=key:self.setMaterial(k,'tint',value))
            self.materialControls[key]=(num,tint)
        self.glassOnly.append(frame)
    def makeMaterialsPage(self):
        _,l=self.page('Window materials','Set each surface independently. 0% is fully transparent; 100% is solid.')
        self.materialsHint=label('Select Liquid Glass on the Theme page to edit these materials.',12,'#9ba9bd');self.materialsHint.setWordWrap(True);l.addWidget(self.materialsHint)
        self.materialsTable(l,SURFACES)
        note=label('Very low opacity can reduce text contrast. Blur depends on the desktop compositor.',12,'#9ba9bd');note.setWordWrap(True);l.addWidget(note)
        l.addStretch()
    def addNumber(self,layout,key,name,lo,hi,suffix=''):
        w,wl=row(False,10);wl.addWidget(label(name,13),1);num=NumberControl(lo,hi,1,suffix,name);num.setMinimumWidth(235);wl.addWidget(num,2);layout.addWidget(w)
        num.changed.connect(lambda v,k=key:self.setValue(k,int(v)));self.numberControls[key]=num;return w
    def makeComponentsPage(self):
        _,l=self.page('Components','Fine-tune the smaller surfaces and window finish.')
        self.componentHint=label('Glass layer controls apply to Liquid Glass only.',12,'#9ba9bd');l.addWidget(self.componentHint)
        self.materialsTable(l,COMPONENTS)
        self.section(l,'Shape and effects');_,gl=self.group(l)
        self.addNumber(gl,'controlRadius','Control roundness',0,18,' px')
        self.addNumber(gl,'windowRadius','Window roundness',0,24,' px')
        self.glassOnly.append(self.addNumber(gl,'rim','Rim and divider strength',0,100,'%'))
        effect,el=row(False,14);self.blurToggle=QCheckBox('Window blur');self.popupBlurToggle=QCheckBox('Popup blur');el.addWidget(self.blurToggle);el.addWidget(self.popupBlurToggle);el.addStretch();gl.addWidget(effect)
        self.blurToggle.toggled.connect(lambda checked:self.setValue('blur',checked));self.popupBlurToggle.toggled.connect(lambda checked:self.setValue('popupBlur',checked));self.glassOnly.append(effect)
        l.addStretch()
    def makeLayoutPage(self):
        _,l=self.page('Layout','Adjust the density of the file browser and navigation.')
        _,gl=self.group(l)
        self.addNumber(gl,'fontSize','Interface text size',12,17,' px')
        self.addNumber(gl,'rowHeight','File row height',28,58,' px')
        self.addNumber(gl,'sideRowHeight','Sidebar row height',28,58,' px')
        self.addNumber(gl,'iconSize','File icon size',16,36,' px')
        l.addStretch()
    def makeGeneralPage(self):
        _,l=self.page('General')
        self.section(l,'Default file explorer');_,gl=self.group(l)
        self.defaultManagerLabel=label('Checking default file explorer…',14,bold=True);gl.addWidget(self.defaultManagerLabel)
        note=label('Set Cappy as the application that opens folders. Desktop-specific shortcuts may still use your system file manager.',12,'#9ba9bd');note.setWordWrap(True);gl.addWidget(note)
        controls,cl=row(False,8);self.makeDefaultBtn=QPushButton('Make default');self.makeDefaultBtn.clicked.connect(self.makeDefault);cl.addWidget(self.makeDefaultBtn)
        self.restoreDefaultBtn=QPushButton('Restore previous');self.restoreDefaultBtn.clicked.connect(self.restoreDefault);cl.addWidget(self.restoreDefaultBtn);cl.addStretch();gl.addWidget(controls)
        self.section(l,'Startup and browsing');_,gl=self.group(l)
        self.generalCombo(gl,'startup','Open Cappy Files to',[('This PC','pc'),('Home folder','home'),('Last visited folder','last')])
        self.generalCombo(gl,'defaultView','Default view for new folders',[('Details','details'),('Icons','icons')])
        self.generalCheck(gl,'hidden','Show hidden files')
        self.generalCheck(gl,'side','Show navigation pane')
        self.section(l,'This PC');_,gl=self.group(l)
        self.generalCheck(gl,'folders','Show folders');self.generalCheck(gl,'drives','Show devices and drives');self.generalCheck(gl,'first','Show drives first')
        l.addStretch()
    def makeSafetyPage(self):
        _,l=self.page('File safety')
        _,gl=self.group(l)
        self.generalCombo(gl,'dropMode','Drag files within Cappy',[('Copy (recommended)','copy'),('Ask every time','ask')])
        info=label('Hold Shift to request a move. Cappy always asks before moving; drops from other applications only copy.',12,'#9ba9bd');info.setWordWrap(True);gl.addWidget(info)
        self.section(l,'Always enabled');_,gl=self.group(l)
        for title_,desc in [
            ('Protect existing files','Never overwrite or merge into an existing destination.'),
            ('Verify copies','Copy into a private staging folder, verify file contents, and publish only completed copies.'),
            ('Keep moves atomic','Only same-filesystem no-overwrite moves. Cross-volume transfers must be copied first.'),
            ('Recoverable deletion','Move to Trash requires confirmation. Permanent deletion and Empty Recycle Bin are disabled.'),
            ('Read-only Windows mounts','Windows and BitLocker mount requests never request write access.')
        ]:
            gl.addWidget(label(title_,14,bold=True));note=label(desc,12,'#9ba9bd');note.setWordWrap(True);gl.addWidget(note)
        l.addStretch()
    def generalCombo(self,layout,key,name,choices):
        w,wl=row(False,8);wl.addWidget(label(name,13),1);combo=QComboBox();combo.setMinimumWidth(175);combo.setAccessibleName(name)
        for text,value in choices:combo.addItem(text,value)
        combo.setCurrentIndex(max(0,combo.findData(self.draft.get(key))));combo.currentIndexChanged.connect(lambda i:self.draft.__setitem__(key,combo.itemData(i)));wl.addWidget(combo);layout.addWidget(w);self.generalControls[key]=combo
    def generalCheck(self,layout,key,name):
        check=QCheckBox(name);check.setChecked(bool(self.draft.get(key)));check.toggled.connect(lambda checked:self.draft.__setitem__(key,checked));layout.addWidget(check);self.generalControls[key]=check
    def changeSection(self,index):
        if index<0:return
        self.pages.setCurrentIndex(index);self.restoreThemeBtn.setVisible(index<=3)
        if index==4:self.refreshDefaultManager()
    def refreshDefaultManager(self):
        current=default_file_manager();self.currentDefault=current
        self.defaultManagerLabel.setText('Current default: '+desktop_display_name(current))
        self.makeDefaultBtn.setEnabled(True);self.makeDefaultBtn.setText('Update launcher' if current==CAPPY_DESKTOP_ID else 'Make default')
        prev=prefs.get('previousFileManager','')
        self.restoreDefaultBtn.setEnabled(current==CAPPY_DESKTOP_ID and bool(prev) and prev!=CAPPY_DESKTOP_ID)
    def makeDefault(self):
        if QMessageBox.question(self,'Set default file explorer?','Register Cappy Files as your default application for folders? This changes your user-level directory association immediately.',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Yes:return
        previous=default_file_manager()
        if previous and previous!=CAPPY_DESKTOP_ID:prefs['previousFileManager']=previous;save()
        try:set_file_manager(CAPPY_DESKTOP_ID)
        except Exception as e:QMessageBox.warning(self,'Default file explorer',str(e))
        self.refreshDefaultManager()
    def restoreDefault(self):
        previous=prefs.get('previousFileManager','')
        if default_file_manager()!=CAPPY_DESKTOP_ID or not previous or previous==CAPPY_DESKTOP_ID:return
        if QMessageBox.question(self,'Restore previous file explorer?',f'Restore {desktop_display_name(previous)} as your default folder application?',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Yes:return
        try:set_file_manager(previous)
        except Exception as e:QMessageBox.warning(self,'Default file explorer',str(e))
        self.refreshDefaultManager()

    def setAdvanced(self,opened):
        self.advancedOpen=bool(opened)
        if not opened and 1<=self.sections.currentRow()<=3:self.sections.setCurrentRow(0)
        for i in range(1,4):self.sections.item(i).setHidden(not opened)
        self.accentRow.setVisible(opened)
        self.sections.setFixedHeight(280 if opened else 142)
        self.advancedToggle.setText('Hide advanced' if opened else 'Advanced')
        self.advancedToggle.setToolTip('Hide detailed controls' if opened else 'Show detailed controls')
        self.advancedToggle.setIcon(ico('up' if opened else 'down'))
        self.advancedToggle.setProperty('iconKey','up' if opened else 'down')
    def syncPreset(self):
        key=self.draft['theme'];current=match_preset(key,self.current())
        choices=preset_choices(key);has_custom=current=='custom' or key in self.draft['appearanceCustomProfiles']
        entries=[(name,desc[0]) for name,desc in choices.items()]
        if has_custom:entries.append(('custom','Custom'))
        with QSignalBlocker(self.presetSelector):
            if [(self.presetSelector.itemData(i),self.presetSelector.itemText(i)) for i in range(self.presetSelector.count())]!=entries:
                self.presetSelector.clear()
                for name,title_ in entries:self.presetSelector.addItem(title_,name)
            self.presetSelector.setCurrentIndex(self.presetSelector.findData(current))
        self.presetDescription.setText(choices[current][1] if current in choices else 'Your own advanced settings, saved separately from the presets.')
    def noteCustom(self):
        key=self.draft['theme']
        if match_preset(key,self.current())=='custom':
            self.draft['appearanceCustomProfiles'][key]=copy.deepcopy(self.current())
        self.syncPreset()
    def selectPreset(self,index):
        name=self.presetSelector.itemData(index);key=self.draft['theme']
        if not name:return
        if match_preset(key,self.current())=='custom':
            self.draft['appearanceCustomProfiles'][key]=copy.deepcopy(self.current())
        if name=='custom':
            custom=self.draft['appearanceCustomProfiles'].get(key)
            if not isinstance(custom,dict):return
            profile=normalize_profile(key,custom,legacy=False)
        else:profile=preset_profile(key,name)
        self.draft['appearanceProfiles'][key]=profile
        self.loadControls();self.previewSoon()
    def setTheme(self,key):
        if key==self.draft['theme']:
            self.tiles[key].setChecked(True);return
        self.draft['theme']=key;self.ensure_profile();self.noteCustom();self.loadControls();self.previewSoon()
    def setIcons(self,index):
        key=self.iconChoice.itemData(index)
        if key:self.draft['icons']=key;self.previewSoon()
    def setValue(self,key,value):
        self.current()[key]=value;self.noteCustom();self.previewSoon()
    def setMaterial(self,key,field,value):
        self.current()['materials'][key][field]=value;self.noteCustom();self.previewSoon()
    def resetMaterial(self,key):
        self.current()['materials'][key]=profile_defaults(self.draft['theme'])['materials'][key]
        m=self.current()['materials'][key];num,tint=self.materialControls[key];num.setValue(m['opacity']);tint.setValue(m['tint']);self.noteCustom();self.previewSoon()
    def resetAccent(self):
        self.setValue('accent','');self.accentEditor.setValue(self.baseAccent())
    def baseAccent(self):
        key=self.draft['theme']
        if key=='System':key='Daylight' if QApplication.instance().styleHints().colorScheme()==Qt.ColorScheme.Light else 'Graphite'
        return THEMES.get(key,THEMES['Midnight'])[10]
    def resetTheme(self):
        key=self.draft['theme'];self.draft['appearanceProfiles'][key]=preset_profile(key,'balanced');self.draft['appearanceCustomProfiles'].pop(key,None);self.loadControls();self.previewSoon()
    def loadControls(self):
        key=self.draft['theme'];profile=self.current();self.syncPreset()
        for name,tile in self.tiles.items():tile.setChecked(name==key)
        with QSignalBlocker(self.iconChoice):self.iconChoice.setCurrentIndex(max(0,self.iconChoice.findData(self.draft['icons'])))
        self.accentEditor.setValue(profile['accent'] or self.baseAccent())
        for name,(num,tint) in self.materialControls.items():
            m=profile['materials'][name];num.setValue(m['opacity']);tint.setValue(m['tint'])
        for name,num in self.numberControls.items():num.setValue(profile[name])
        with QSignalBlocker(self.blurToggle),QSignalBlocker(self.popupBlurToggle):
            self.blurToggle.setChecked(profile['blur']);self.popupBlurToggle.setChecked(profile['popupBlur'])
        glass=key=='Liquid Glass'
        for w in self.glassOnly:w.setEnabled(glass)
        self.materialsHint.setVisible(not glass);self.componentHint.setVisible(not glass)
    def previewSoon(self):self.previewTimer.start()
    def refreshLabels(self):
        for w in self.findChildren(QLabel):
            if w.property('tone') is not None:style_label(w)
        for i in range(self.sections.count()):
            item=self.sections.item(i);item.setIcon(ico(item.data(Qt.UserRole),surface_ink('dialog')))
        self.update()
    def preview(self,force=False):
        apply_theme(QApplication.instance());sig=(tuple(theme_colors),self.draft['icons'],theme_name)
        # Material changes don't rescan directories or alter tab/view selection.
        self.owner.retheme(rebuild=force or sig!=self.lastSignature);self.lastSignature=sig
        self.refreshLabels()
    def done(self,result):
        global APPEARANCE_DRAFT
        self.previewTimer.stop()
        general_changed=False
        if result==QDialog.Accepted:
            if not self.draft.get('folders') and not self.draft.get('drives'):self.draft['folders']=True
            general_changed=any(prefs.get(k,self.generalDefaults[k])!=self.draft[k] for k in self.generalDefaults)
            for key,val in self.draft.items():prefs[key]=copy.deepcopy(val)
            # Keep the former setting coherent for older preview builds.
            prefs['glassOpacity']=normalize_profile('Liquid Glass',self.draft['appearanceProfiles'].get('Liquid Glass'))['materials']['main']['opacity']
            save()
        APPEARANCE_DRAFT=None
        apply_theme(QApplication.instance());self.owner.retheme(rebuild=True)
        if general_changed:
            self.owner.side.setVisible(prefs.get('side',True))
            if not self.owner.analysis and not self.owner.transferBusy:self.owner.refresh()
        super().done(result)

class SizeDelegate(QStyledItemDelegate):
    def __init__(self,owner,parent):super().__init__(parent);self.owner=owner
    def paint(self,painter,option,index):
        path=index.data(Qt.UserRole)
        if not path:return super().paint(painter,option,index)
        opt=QStyleOptionViewItem(option);self.initStyleOption(opt,index)
        text=opt.text;opt.text='';style=opt.widget.style() if opt.widget else QApplication.style()
        style.drawControl(QStyle.CE_ItemViewItem,opt,painter,opt.widget)
        painter.save();painter.setRenderHint(QPainter.Antialiasing)
        selected=bool(option.state&QStyle.State_Selected)
        rect=option.rect.adjusted(8,3,-12,-3)
        color=QColor(component_ink('main','selection') if selected else theme_colors[9])
        painter.setFont(opt.font)
        if path in self.owner.calculating:
            painter.setPen(color);painter.drawText(rect,Qt.AlignRight|Qt.AlignVCenter,'Scanning…')
        elif path in self.owner.calculated:
            painter.setPen(QColor(component_ink('main','selection') if selected else theme_colors[9]));painter.drawText(rect,Qt.AlignRight|Qt.AlignVCenter,size(self.owner.calculated[path]))
        else:
            hovered=bool(option.state&QStyle.State_MouseOver)
            font=QFont(opt.font);font.setUnderline(hovered)
            painter.setFont(font);painter.setPen(QColor(component_ink('main','selection') if selected else surface_accent() if hovered else theme_colors[9]))
            painter.drawText(rect,Qt.AlignRight|Qt.AlignVCenter,'Calculate')
        painter.restore()
    def editorEvent(self,e,model,option,index):
        path=index.data(Qt.UserRole)
        if path and e.type()==QEvent.MouseButtonRelease and e.button()==Qt.LeftButton and option.rect.contains(e.position().toPoint()):
            self.owner.calculate([path]);return True
        return super().editorEvent(e,model,option,index)
class SegmentBar(QWidget):
    def __init__(self,categories,total):
        super().__init__();self.categories=categories;self.total=total;self.setFixedHeight(20)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        clip=QPainterPath();clip.addRoundedRect(QRectF(self.rect()),7,7);p.setClipPath(clip);p.fillRect(self.rect(),QColor(theme_colors[6]))
        x=0.
        for k,n in self.categories:
            w=self.width()*n/max(1,self.total);p.fillRect(QRectF(x,0,w+.3,self.height()),QColor(CATEGORY_COLORS[k]));x+=w
        p.end()
def icon_available(name):
    return any((Path(root)/name/'index.theme').is_file() for root in QIcon.themeSearchPaths())
def apply_theme(a):
    global theme_name,theme_colors,accent
    theme_name=appearance_value('theme','Midnight')
    key=theme_name
    if key=='System':key='Daylight' if a.styleHints().colorScheme()==Qt.ColorScheme.Light else 'Graphite'
    old_colors=theme_colors
    profile=appearance_profile();palette=list(THEMES.get(key,THEMES['Midnight']))
    if profile['accent']:
        palette[10]=profile['accent']
        if key!='Liquid Glass':
            bg=QColor(palette[0]);ac=QColor(palette[10]);t=.26
            palette[7]=QColor(round(bg.red()*(1-t)+ac.red()*t),round(bg.green()*(1-t)+ac.green()*t),round(bg.blue()*(1-t)+ac.blue()*t)).name()
    theme_colors=tuple(palette)
    if key=='Liquid Glass':
        palette[8]=surface_ink('main');palette[9]=surface_ink('main',True)
        theme_colors=tuple(palette)
    base,top,nav,side,active,card,line,selected,fg,muted,accent=theme_colors
    if old_colors!=theme_colors:ico.cache_clear()
    chosen=appearance_value('icons','Cappy')
    icon_name=SYSTEM_ICON_THEME if chosen in ('System','Cappy') else 'breeze' if chosen=='Breeze' else chosen
    if QIcon.themeName()!=icon_name:QIcon.setThemeName(icon_name)
    pal=a.palette()
    for role,c in [('Window',base),('Base',base),('AlternateBase',base),('Text',fg),('WindowText',fg),('Button',card),('ButtonText',fg),('Highlight',selected),('HighlightedText',fg),('PlaceholderText',muted)]:pal.setColor(getattr(QPalette,role),QColor(c))
    if key=='Liquid Glass':
        for role in (QPalette.Base,QPalette.Window,QPalette.AlternateBase):pal.setColor(role,QColor(0,0,0,0))
    if pal!=a.palette():a.setPalette(pal)
    values={'#191d25':base,'#13171e':top,'#20252f':nav,'#1d222b':side,'#181c24':top,'#b5bfce':muted,'#2b3341':active,'#303947':active,'#414c5c':selected,'#294464':selected,'#161b23':base,'#37404d':line,'#79b5ff':accent,'#1d222c':side,'#303641':line,'#1b2029':side,'#b5c2d4':muted,'#313843':line,'#2b3441':active,'#252e3c':active,'#222934':card,'#333d4c':line,'#283445':active,'#557192':accent,'#242b36':card,'#414b58':line,'#354860':selected,'#414957':line,'#485463':muted,'#303742':line,'white':fg}
    css="""
    *{font:14px "Noto Sans";outline:none}
    QMainWindow,#root{background:transparent}
    #tabs{background:transparent}
    #nav,#tools{background:transparent;border-bottom:1px solid #303742}
    QTabBar::tab{background:#181c24;padding:5px 10px;min-width:148px;margin-right:3px;border-radius:7px;color:#b5bfce}
    QTabBar::tab:selected{background:#2b3341;color:white}
    QToolButton{border:none;background:transparent;padding:6px 8px;border-radius:6px}
    QToolButton:hover,QTabBar::tab:hover{background:#303947}
    QToolButton:pressed{background:#414c5c}
    QToolButton:checked,QListWidget::item:selected,QTableWidget::item:selected{background:#294464;color:white}
    QLineEdit,#crumb{background:#161b23;border:1px solid #37404d;border-radius:7px;min-height:32px;padding:0 6px}
    QLineEdit:focus{border-color:#79b5ff}
    #side{background:transparent;border-right:1px solid #303641}
    #side QToolButton{padding:8px 10px}
    QSplitter::handle{background:#303641;width:2px}
    QAbstractItemView,QScrollArea{border:none;background:#191d25}
    #side QListWidget{background:transparent}
    QListWidget::item{padding:8px;border-radius:6px;margin:1px 0}
    QTableWidget::item{padding:0 10px;border:none}
    QHeaderView::section{background:#1b2029;color:#b5c2d4;padding:9px 10px;border:none;border-bottom:1px solid #313843;font-size:13px}
    QHeaderView::section:hover{background:#2b3441}
    QTableWidget::item:hover:!selected,QListWidget::item:hover:!selected{background:#252e3c}
    #folderTile{background:transparent;border:1px solid transparent;border-radius:8px}
    #folderTile:hover{background:#283445}
    #driveTile,#card{background:#222934;border:1px solid #333d4c;border-radius:10px}
    #driveTile:hover,#card:hover{background:#283445;border-color:#333d4c}
    #folderTile[dropHot="true"],#driveTile[dropHot="true"]{background:#294464;border:1px solid #79b5ff}
    #storageMeter{background:#333d4c;border:0;border-radius:3px}
    #storageMeter::chunk{background:#79b5ff;border-radius:3px}
    #storageMeter[lowSpace="true"]::chunk{background:#ff957e}
    QMenu{background:#242b36;border:1px solid #414b58;border-radius:11px;padding:5px}
    QMenu::item{padding:8px 25px 8px 28px;border-radius:6px;margin:1px 2px;color:white}
    QMenu::item:selected{background:#354860}
    QMenu::separator{height:1px;background:#414957;margin:5px 8px}
    QDialog{background:transparent;color:white;border:0}
    QToolTip{background:#242b36;border:1px solid #414b58;color:white;padding:6px;border-radius:6px}
    QComboBoxPrivateContainer{background:transparent;border:0;border-radius:10px;padding:4px}
    QAbstractSpinBox{background:#161b23;border:1px solid #37404d;border-radius:7px;color:white;padding:5px 6px}
    QAbstractSpinBox:focus{border-color:#79b5ff}
    QSlider::groove:horizontal{height:4px;background:#414957;border-radius:2px}
    QSlider::sub-page:horizontal{background:#79b5ff;height:4px;border-radius:2px}
    QSlider::handle:horizontal{background:#79b5ff;border:2px solid #191d25;width:14px;height:14px;margin:-6px 0;border-radius:8px}
    QCheckBox{spacing:8px;color:white}
    #settingsRail{background:#1d222c;border-right:1px solid #303641}
    #settingsFooter{border-top:1px solid #303641}
    #settingGroup{background:#222934;border:1px solid #333d4c;border-radius:10px}
    #settingsRail QListWidget{background:transparent}
    #settingsRail QListWidget::item{padding:10px 9px;margin:2px 0}
    #settingsPrimary{background:#294464;border:1px solid #557192;font-weight:600}
    #settingsPrimary:hover{background:#354860}
    #themePreviewTile{background:#222934;border:1px solid #333d4c;padding:6px 4px;color:white;border-radius:8px}
    #themePreviewTile:hover{background:#283445}
    #themePreviewTile:checked{border:2px solid #79b5ff;background:#283445}

    QScrollBar:vertical{width:10px;background:transparent}
    QScrollBar::handle:vertical{background:#485463;min-height:32px;border-radius:4px}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
    
    #hero{background:transparent;border:none}
    #winClose:hover{background:#c42b36;color:white}
    QToolButton:disabled,QPushButton:disabled{color:#9ba9bd}
    QComboBox,QPushButton{background:#222934;border:1px solid #333d4c;border-radius:6px;padding:7px 12px;color:white}
    QComboBox:hover,QPushButton:hover{background:#283445;border-color:#557192}
    QComboBox QAbstractItemView{background:transparent;selection-background-color:#294464;color:white;padding:4px;border-radius:7px;outline:0}
    QTabBar::tab{min-width:90px;padding:5px 8px}
    """
    # One-pass replacement avoids replacing values that have already been mapped.
    css=re.sub('|'.join(map(re.escape,values)),lambda m:values[m[0]],css)
    r=profile['controlRadius']; font=profile['fontSize']
    css=css.replace('font:14px "Noto Sans"',f'font:{font}px "Noto Sans"')
    css+=f"""
    QToolButton,QLineEdit,#crumb,QComboBox,QPushButton,QAbstractSpinBox{{border-radius:{r}px}}
    QTabBar::tab,QListWidget::item,QMenu::item{{border-radius:{r}px}}
    QMenu,QComboBoxPrivateContainer{{border-radius:{min(16,r+3)}px}}
    QDialog{{border-radius:{profile['windowRadius']}px}}
    #card,#driveTile,#settingGroup{{border-radius:{r+2}px}}
    #side QListWidget::item{{padding:4px 8px}}
    QToolButton:focus,QPushButton:focus,QComboBox:focus{{border:1px solid {accent}}}
    """
    if key=='Liquid Glass':
        mc=lambda name:rgba(material_color(name,profile))
        ink=lambda name:surface_ink(name)
        muted_ink=lambda name:surface_ink(name,True)
        rim=QColor(ink('main'));rim.setAlpha(round(255*profile['rim']/100))
        line=rgba(rim);menu_rim=QColor(ink('menu'));menu_rim.setAlpha(rim.alpha());dlg_rim=QColor(ink('dialog'));dlg_rim.setAlpha(rim.alpha())
        menu_line=rgba(menu_rim);dialog_line=rgba(dlg_rim)
        selection=mc('selection');hover=mc('hover');popup_radius=min(16,r+3)
        css+=f"""
        QMainWindow,#root,QStackedWidget,QAbstractItemView,QScrollArea,QScrollArea > QWidget > QWidget{{background:transparent;color:{ink('main')};}}
        #tabs,#nav,#tools,#side{{background:transparent;}}
        #tabs,#nav,#tools{{border-bottom:1px solid {line};}}
        #side{{border-right:1px solid {line};}}
        #tabs QToolButton,QTabBar::tab{{color:{ink('title')};}}
        #nav QToolButton,#nav QLineEdit,#nav #crumb{{color:{ink('navigation')};}}
        #tools QToolButton{{color:{ink('commands')};}}
        #side QToolButton,#side QAbstractItemView{{color:{ink('sidebar')};}}
        QSplitter::handle{{background:{line};}}
        QLineEdit,#crumb,QAbstractSpinBox{{background:{mc('field')};border:1px solid {line};border-radius:{r}px;}}
        QLineEdit:focus,QAbstractSpinBox:focus{{border-color:{surface_accent('main')};}}
        QTabBar::tab{{background:transparent;color:{muted_ink('title')};}}
        QTabBar::tab:selected{{background:{mc('tab')};color:{component_ink('title','tab')};}}
        QToolButton:hover,QTabBar::tab:hover,#folderTile:hover{{background:{hover};}}
        QToolButton:pressed{{background:{selection};}}
        QToolButton:checked,QListWidget::item:selected,QTableWidget::item:selected{{background:{selection};color:{component_ink('main','selection')};}}
        #side QToolButton:checked,#side QListWidget::item:selected{{color:{component_ink('sidebar','selection')};}}
        QTableWidget::item:hover:!selected,QListWidget::item:hover:!selected{{background:{hover};}}
        QHeaderView::section{{background:{mc('field')};border-bottom:1px solid {line};color:{muted_ink('main')};}}
        QHeaderView::section:hover{{background:{hover};}}
        #hero,#folderTile{{background:transparent;}}
        #folderTile:hover{{background:{hover};}}
        #driveTile,#card,#settingGroup{{background:{mc('card')};border:1px solid {line};border-radius:{r+2}px;}}
        #driveTile:hover,#card:hover{{background:{hover};border-color:{line};}}
        #folderTile[dropHot="true"],#driveTile[dropHot="true"]{{background:{selection};border:1px solid {surface_accent('main')};}}
        #storageMeter{{background:{line};border:0;border-radius:3px;}}
        #storageMeter::chunk{{background:{surface_accent('main','card')};border-radius:3px;}}
        #storageMeter[lowSpace="true"]::chunk{{background:#ff957e;}}
        QScrollBar::handle:vertical{{background:{line};}}
        QDialog{{background:transparent;color:{ink('dialog')};border:0;}}
        QDialog QLabel,QDialog QAbstractItemView,QDialog QCheckBox,QDialog QLineEdit,QDialog QAbstractSpinBox,QDialog QComboBox,QDialog QPushButton,QDialog QToolButton{{color:{ink('dialog')};}}
        QDialog QComboBox,QDialog QPushButton,QDialog QAbstractSpinBox,QDialog QLineEdit{{background:{mc('field')};border:1px solid {dialog_line};}}
        QDialog QComboBox:hover,QDialog QPushButton:hover{{background:{hover};}}
        QDialog QPushButton:disabled{{color:{muted_ink('dialog')};border-color:{dialog_line};}}
        QDialog QListWidget::item:selected{{color:{component_ink('dialog','selection')};background:{selection};}}
        QMenu,QToolTip{{background:{mc('menu')};color:{ink('menu')};border:1px solid {menu_line};border-radius:{popup_radius}px;}}
        QComboBoxPrivateContainer{{background:transparent;color:{ink('menu')};border:0;}}
        QMenu{{padding:6px;}}
        QMenu::item{{color:{ink('menu')};background:transparent;}}
        QMenu::item:selected{{background:{selection};color:{component_ink('menu','selection')};}}
        QMenu::separator{{background:{menu_line};}}
        QComboBox QAbstractItemView{{background:transparent;color:{ink('menu')};border:0;selection-background-color:{selection};}}
        QComboBoxPrivateContainer QAbstractItemView{{background:transparent;color:{ink('menu')};selection-background-color:{selection};border:0;}}
        #settingsRail{{background:{mc('field')};border-right:1px solid {dialog_line};}}
        #settingsFooter{{border-top:1px solid {dialog_line};}}
        #settingsPrimary{{background:{selection};border:1px solid {surface_accent('dialog')};color:{ink('dialog')};font-weight:600;}}
        #settingsPrimary:hover{{background:{hover};}}
        #themePreviewTile{{background:{mc('card')};border:1px solid {dialog_line};color:{ink('dialog')};}}
        #themePreviewTile:hover{{background:{hover};}}
        #themePreviewTile:checked{{background:{mc('tab')};border:2px solid {surface_accent('dialog')};}}
        QSlider::groove:horizontal{{background:{dialog_line};}}
        QSlider::sub-page:horizontal{{background:{surface_accent('dialog')};}}
        QSlider::handle:horizontal{{background:{surface_accent('dialog')};border-color:{material_color('dialog',profile).name()};}}
        """
    if a.styleSheet()!=css:a.setStyleSheet(css)
    if hasattr(a,'popupMaterials'):a.popupMaterials.refresh()
def app():
    global SYSTEM_ICON_THEME
    a=QApplication(sys.argv);a.setStyle('Fusion');a.setApplicationName('Cappy Files');a.setDesktopFileName('org.cappyfiles.Preview')
    SYSTEM_ICON_THEME=QIcon.themeName() or 'breeze'
    QIcon.setThemeSearchPaths(list(dict.fromkeys([str(Path(H)/'.local/share/icons'),str(Path(H)/'.icons')]+QIcon.themeSearchPaths()+['/usr/share/icons'])))
    a.popupMaterials=PopupMaterials(a);a.installEventFilter(a.popupMaterials)
    apply_theme(a)
    if a.platformName()=='offscreen':a.aboutToQuit.connect(a.clipboard().clear)
    return a
if __name__=='__main__':
    a=app();w=Explorer();w.show()
    if len(sys.argv)>1 and os.path.isdir(sys.argv[1]):w.go(os.path.abspath(sys.argv[1]))
    sys.exit(a.exec())
