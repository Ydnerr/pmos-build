#!/usr/bin/env python3
# Gaya polos yang ngikut home live tiles, cuma buat satu HP (bukan PR): kotak, huruf tipis, item, warna aksen
# Windows Phone 8. Dijalanin di folder sumber Cheip sesudah semua branch digabung. Tiap perubahan dicocokin dulu,
# jadi kalau kode Cheip-nya berubah, skrip ini berhenti dan nunjukin barisnya.
import re
class F:
    def __init__(s,p): s.p=p; s.t=open(p,encoding='utf-8').read()
    def g(s,a,b,n=1):
        assert s.t.count(a)==n,(s.p,s.t.count(a),a[:110]); s.t=s.t.replace(a,b); return s
    def part(s,a,b): i=s.t.index(a); return i,s.t.index(b,i)
    def save(s): open(s.p,'w',encoding='utf-8').write(s.t)

# ---- theme
f=F('shell/ui/theme.slint')
f.g('    in-out property <bool> flat: false;\n','''    in-out property <bool> flat: false;
    // The look of the live tiles everywhere: plain, square, thin letters
    in-out property <bool> tiles: false;
    // what was drawn once is kept as a picture: scrolling only moves it
    in-out property <bool> keep: true;
''')
f.t=re.sub(r'(out property <length> r-\w+: )(\d+px);',r'\1self.tiles ? 0px : \2;',f.t)
f.g('display: "Google Sans Rounded";','display: self.tiles ? self.body : "Google Sans Rounded";')
f.save()

# ---- shared parts
f=F('shell/ui/components.slint')
f.g('''        border-radius: 4.5px;
        background: root.fg.with-alpha(0.24);
        clip: true;
''','''        border-radius: Theme.tiles ? 0px : 4.5px;
        background: root.fg.with-alpha(0.24);
        border-width: Theme.tiles ? 1px : 0px; border-color: root.fg;
        clip: true;
''')
f.g('            border-radius: 2.5px;\n            background: root.fill;','            border-radius: Theme.tiles ? 0px : 2.5px;\n            background: root.fill;')
f.g('''    if root.system || !Shell.app-open: HorizontalLayout {
''','''    // live tiles: the network at the left, the battery and the time at the right
    if (root.system || !Shell.app-open) && Theme.tiles: HorizontalLayout {
        width: root.width; height: root.height; padding-left: 12px; padding-right: 12px; spacing: 9px;
        if Sys.has-cell: Rectangle {
            width: 15px;
            for b in 4: Rectangle { x: b * 4px; width: 3px; height: 4px + b * 2.6px; y: 21px - self.height; background: b < Sys.cell-bars ? root.fg : root.fg.with-alpha(0.3); }
        }
        if Sys.has-cell && Sys.cell-tech != "": Text { text: Sys.cell-tech; color: root.fg; font-family: Theme.body; font-size: 11px; font-weight: 600; vertical-alignment: center; horizontal-stretch: 0; }
        if Sys.wifi-on && Sys.has-wifi && Sys.wifi-connected: Icon { d: Sys.wifi-level >= 4 ? Icons.wifi-4 : Sys.wifi-level == 3 ? Icons.wifi-3 : Sys.wifi-level == 2 ? Icons.wifi-2 : Icons.wifi-1; size: 16px; tint: root.fg; y: 6px; }
        if Sys.bt-connected: Icon { d: Icons.bluetooth-f; size: 15px; tint: root.fg; y: 6.5px; }
        if Sys.dnd-on: Icon { d: Icons.dnd-f; size: 15px; tint: root.fg; y: 6.5px; }
        if Sys.ringer > 0: Icon { d: Sys.ringer == 1 ? Icons.vibrate-f : Icons.bell-off-f; size: 15px; tint: root.fg; y: 6.5px; }
        if root.note && root.notifs: Icon { d: Icons.music-f; size: 14px; tint: root.fg; y: 7px; }
        if root.notifs: HorizontalLayout { spacing: 6px; horizontal-stretch: 0; for g[i] in Sys.notif-icons: Icon { visible: i < root.max-icons; width: i < root.max-icons ? 14px : 0px; d: g; size: 14px; tint: root.fg; y: 7px; } }
        Rectangle { horizontal-stretch: 1; }
        if root.pct-a > 0: Text { text: Sys.battery + "%"; color: root.fg.with-alpha(root.pct-a); font-family: Theme.body; font-size: 14px; vertical-alignment: center; horizontal-stretch: 0; }
        if Sys.has-battery: Battery { y: 7px; fg: root.fg; }
        if root.show-time: Text { text: Sys.time; color: root.fg.with-alpha(root.time-a); font-family: Theme.body; font-size: 14px; vertical-alignment: center; horizontal-stretch: 0; }
    }
    if (root.system || !Shell.app-open) && !Theme.tiles: HorizontalLayout {
''')
f.g('out property <string> path: Style.icon-shape == 0','out property <string> path: Theme.tiles ? "M0 0H100V100H0Z" : Style.icon-shape == 0')
f.g('border-radius: Style.icon-shape == 0 ? root.size / 2 : root.size * 0.32;','border-radius: Theme.tiles ? 0px : Style.icon-shape == 0 ? root.size / 2 : root.size * 0.32;',2)
f.g('border-radius: ta.pressed ? 10px : self.height / 2;','border-radius: Theme.tiles ? 0px : ta.pressed ? 10px : self.height / 2;')
f.g('border-radius: self.sel ? 22px : (sa.pressed ? 14px : 8px);','border-radius: Theme.tiles ? 0px : self.sel ? 22px : (sa.pressed ? 14px : 8px);')
f.g('background: self.sel ? Theme.secondary-container : Theme.container-highest;','background: self.sel ? (Theme.tiles ? Theme.primary : Theme.secondary-container) : Theme.container-highest;')
f.g('border-radius: 8px;\n    background: root.selected','border-radius: Theme.r-sm;\n    background: root.selected')
f.g('border-radius: ta.pressed ? self.height * 0.22 : (root.large ? 28px : 16px);','border-radius: Theme.tiles ? 0px : ta.pressed ? self.height * 0.22 : (root.large ? 28px : 16px);')
f.g('border-top-left-radius: 28px; border-top-right-radius: 28px;','border-top-left-radius: Theme.r-xl; border-top-right-radius: Theme.r-xl;')
f.g('border-radius: root.track / 2;','border-radius: Theme.tiles ? 0px : root.track / 2;',2)
f.g('background: Theme.secondary-container;\n        Rectangle { x: parent.width - 10px;','background: Theme.tiles ? Theme.container-highest : Theme.secondary-container;\n        Rectangle { x: parent.width - 10px;')
# the name of an app, large, thin and small letters
f.g("""        text: root.title;
        color: Theme.on-surface;
        font-family: Theme.display;
        font-size: 30px;
        font-weight: 500;
""","""        text: Theme.tiles ? root.title.to-lowercase() : root.title;
        color: Theme.on-surface;
        font-family: Theme.tiles ? Theme.light : Theme.display;
        font-size: Theme.tiles ? 40px : 30px;
        font-weight: Theme.tiles ? 300 : 500;
""")
i,j=f.part('export component Title inherits Text {','export component Avatar'); b=f.t[i:j]
b=b.replace('font-family: Theme.display;','font-family: Theme.tiles ? Theme.light : Theme.display;'); b=re.sub(r'font-weight: (\d+);',r'font-weight: Theme.tiles ? 300 : \1;',b)
f.t=f.t[:i]+b+f.t[j:]
# the switch: an outlined track, filled when on, and a white block at its end
f.g('''    border-radius: 16px;
    background: root.on ? Theme.primary : Theme.container-highest;
    border-width: root.on ? 0px : 2px;
''','''    border-radius: Theme.r-lg;
    background: Theme.tiles ? transparent : root.on ? Theme.primary : Theme.container-highest;
    border-width: root.on || Theme.tiles ? 0px : 2px;
''')
f.g('''    thumb := Rectangle {
        property <length> s: ta.pressed ?''','''    if Theme.tiles: Rectangle {
        y: 6px; height: 20px; border-width: 2px; border-color: Theme.on-surface-variant;
        Rectangle { x: 4px; y: 4px; width: parent.width - 8px; height: 12px; background: root.on ? Theme.primary : transparent; }
    }
    if Theme.tiles: Rectangle {
        x: root.on ? root.width - 12px : 0px; y: 4px; width: 12px; height: 24px; background: Theme.on-surface;
        animate x { duration: 160ms * Theme.pace; easing: Theme.decel; }
    }
    thumb := Rectangle {
        visible: !Theme.tiles;
        property <length> s: ta.pressed ?''')
f.save()

# ---- the page of tiles
f=F('shell/ui/tiles.slint')
i,j=f.part('component TileWords','export component TilesHome'); b=f.t[i:j]
b=b.replace('font-family: Theme.display; font-weight: 500; font-size: 16px * root.k;','font-family: Theme.body; font-size: 16px * root.k;')
b,n=re.subn(r'font-family: Theme\.display; font-weight: 500;','font-family: Theme.light; font-weight: 300;',b)
b,n=re.subn(r'font-family: Theme\.display; font-size: (34px \* root\.k|18px|17px|parent\.width \* 0\.86); font-weight: 500;',r'font-family: Theme.light; font-size: \1; font-weight: 300;',b)
b=b.replace('border-radius: self.width * 0.24; clip: true;','clip: true;')
a='    background: Tiles.glass ? root.veil.with-alpha(Tiles.alpha) : Theme.primary-container;\n    clip: true;\n'
assert b.count(a)==1
b=b.replace(a,a+'    // (not while it turns: it would be drawn anew on every step)\n    cache-rendering-hint: Theme.keep && (root.slide == 0 || root.slide == 1);\n')
f.t=f.t[:i]+b+f.t[j:]
f.g('    Wallpaper { dim: root.editing ? 0.35 : (Theme.dark ? 0.12 : 0); }\n','''    if Tiles.glass: Wallpaper { dim: root.editing ? 0.35 : (Theme.dark ? 0.12 : 0); }
    if !Tiles.glass: Rectangle { background: Theme.surface; }
''')
i,j=f.part('            // under the last tile: to the list','        all := Rectangle {'); b=f.t[i:j]
assert b.count('Style.wp-ink')>=3
b=b.replace('Style.wp-ink','arrow.ink').replace('            if !root.editing && root.out <= 0: Rectangle {\n','            if !root.editing && root.out <= 0: arrow := Rectangle {\n                property <color> ink: Tiles.glass ? Style.wp-ink : Theme.on-surface;\n')
f.t=f.t[:i]+b+f.t[j:]
f.g('''            if root.out < 0.25: Text { x: 20px; y: 40px; text: @tr("All apps"); color: Theme.on-surface; font-family: Theme.display; font-size: 28px; font-weight: 500; }
''','')
f.g('x: 0; y: 88px; width: root.uw; height: parent.height - self.y;','x: 0; y: 36px; width: root.uw; height: parent.height - self.y;')
f.g('''                for r[i] in Tiles.list: Rectangle {
                    height: 58px;
''','''                for r[i] in Tiles.list: Rectangle {
                    height: 58px;
                    cache-rendering-hint: Theme.keep && root.out <= 0;
''')
f.g('Text { text: r.head; color: Theme.primary; font-family: Theme.display; font-size: 22px; font-weight: 500; }','Text { x: 7px; y: 11px; text: r.head.to-lowercase(); color: Theme.primary; font-family: Theme.body; font-size: 24px; }')
f.g('font-family: Theme.body; font-size: 17px; vertical-alignment: center; overflow: elide;\n                        }\n                        if r.head == "" && r.pinned','font-family: Theme.light; font-weight: 300; font-size: 24px; vertical-alignment: center; overflow: elide;\n                        }\n                        if r.head == "" && r.pinned')
f.g('Text { text: l.l; color: l.row >= 0 ? Theme.on-primary : Theme.on-surface.with-alpha(0.38); font-family: Theme.display; font-size: parent.width * 0.42; font-weight: 500; }','Text { x: 7px; y: parent.height - self.height - 2px; text: l.l.to-lowercase(); color: l.row >= 0 ? Theme.on-primary : Theme.on-surface.with-alpha(0.38); font-family: Theme.body; font-size: parent.width * 0.46; }')
f.save()

# ---- Settings
f=F('shell/ui/settings.slint')
f.g('''component GroupItem inherits Rectangle {
''','''component GroupItem inherits Rectangle {
    cache-rendering-hint: Theme.tiles && Theme.keep;
    // live tiles: thin letters on black, no cards
    out property <string> font: Theme.tiles ? Theme.light : Theme.body;
    out property <length> size: Theme.tiles ? 22px : 17px;
    out property <length> pad: Theme.tiles ? 8px : 20px;
''')
for c,w in (('top-left','first'),('top-right','first'),('bottom-left','last'),('bottom-right','last')):
    f.g(f'border-{c}-radius: root.{w} ? 28px : 6px;',f'border-{c}-radius: Theme.tiles ? 0px : root.{w} ? 28px : 6px;')
f.g('    background: root.pressed ? Theme.container-highest : Theme.container-high;\n    animate','    background: root.pressed ? Theme.container-highest : Theme.tiles ? transparent : Theme.container-high;\n    animate')
f.g('background: root.current ? Theme.secondary-container : root.pressed ? Theme.container-highest : Theme.container-high;','background: Theme.tiles ? transparent : root.current ? Theme.secondary-container : root.pressed ? Theme.container-highest : Theme.container-high;')
f.g('''    Rectangle {
        x: 16px; width: 40px; height: 40px; border-radius: 20px;
        background: mod(root.hue, 3)''','''    if !Theme.tiles: Rectangle {
        x: 16px; width: 40px; height: 40px; border-radius: 20px;
        background: mod(root.hue, 3)''')
f.g('''        x: 72px; width: parent.width - 88px; alignment: center; spacing: 2px;
        Text { text: root.label;''','''        x: Theme.tiles ? root.pad : 72px; width: parent.width - self.x - 16px; alignment: center; spacing: Theme.tiles ? 0px : 2px;
        if Theme.tiles: Text { text: root.label.to-lowercase(); color: root.current || root.pressed ? Theme.primary : Theme.on-surface; font-family: root.font; font-size: 30px; font-weight: 300; overflow: elide; }
        if !Theme.tiles: Text { text: root.label;''')
f.g('if root.detail != "": Text { text: root.detail; color: root.current ? Theme','if root.detail != "": Text { text: root.detail; color: root.current && !Theme.tiles ? Theme')
f.g('font-family: Theme.display; font-weight: 500; font-size: root.wide ? 28px : 40px; vertical-alignment: center; horizontal-alignment: root.wide ? left : center; }','font-family: Theme.display; font-weight: 500; font-size: root.wide ? 28px : 40px; vertical-alignment: center; horizontal-alignment: root.wide ? left : center; visible: !Theme.tiles; }\n                if Theme.tiles: Rectangle { height: 76px; Text { x: 8px; text: root.name.to-lowercase(); color: Theme.on-surface; font-family: Theme.light; font-weight: 300; font-size: 54px; } }')
f.g('Text { height: root.wide ? 64px : 96px; text: @tr("Settings");','Text { height: Theme.tiles ? 0px : root.wide ? 64px : 96px; text: root.name;')
f.g('''    property <string> kept-label: Sys.standby-kept;
''','''    property <string> kept-label: Sys.standby-kept;
    property <string> name: @tr("Settings");
''')
f.g('height: 56px; border-radius: 28px; background: Theme.container-high;\n                    Icon { x: 18px; d: Icons.search;','height: Theme.tiles ? 46px : 56px; border-radius: Theme.r-xl; background: Theme.tiles ? transparent : Theme.container-high; border-width: Theme.tiles ? 2px : 0px; border-color: Theme.outline;\n                    Icon { x: 18px; d: Icons.search;')
# group names and rows
f.g('x: 20px; width: parent.width - 40px; height: parent.height - 8px;\n        text: root.text;','x: Theme.tiles ? 8px : 20px; width: parent.width - 40px; height: parent.height - 8px;\n        text: root.text;')
f.g('background: root.item.kind == 8 ? transparent : root.pressed ?','background: root.item.kind == 8 || (Theme.tiles && !root.pressed) ? transparent : root.pressed ?')
f.g('x: 20px; y: 12px; width: parent.width - 40px;\n        visible: root.item.kind == 8;','x: root.pad; y: 12px; width: parent.width - 40px;\n        visible: root.item.kind == 8;')
f.g('Icon { x: 18px; d: root.item.glyph;','Icon { x: root.pad - 2px; d: root.item.glyph;')
f.g('property <length> tx: root.item.glyph != "" ? 58px : 20px;','property <length> tx: root.pad + (root.item.glyph != "" ? 38px : 0px);')
f.g('font-family: Theme.body; font-size: 17px; wrap: root.item.kind == 4','font-family: root.font; font-size: root.size; wrap: root.item.kind == 4')
f.g('Text { x: 20px; width: parent.width - 80px; height: parent.height; text: root.label; color: Theme.on-surface; font-family: Theme.body; font-size: 17px;','Text { x: root.pad; width: parent.width - 80px; height: parent.height; text: root.label; color: Theme.on-surface; font-family: root.font; font-size: root.size;')
f.g('x: 20px; width: parent.width - 100px; alignment: center; spacing: 2px;','x: root.pad; width: parent.width - 100px; alignment: center; spacing: 2px;')
f.g('color: root.enabled ? Theme.on-surface : Theme.on-surface.with-alpha(0.45); font-family: Theme.body; font-size: 17px; wrap: word-wrap; }','color: root.enabled ? Theme.on-surface : Theme.on-surface.with-alpha(0.45); font-family: root.font; font-size: root.size; wrap: word-wrap; }')
i,j=f.part('component ChoiceItem','// Colors of the kinds of data'); b=f.t[i:j]
assert b.count('x: 20px; width: parent.width - 40px; alignment: center')==2 and b.count('font-family: Theme.body; font-size: 17px;')==2
f.t=f.t[:i]+b.replace('x: 20px; width: parent.width - 40px; alignment: center','x: root.pad; width: parent.width - 40px; alignment: center').replace('font-family: Theme.body; font-size: 17px;','font-family: root.font; font-size: root.size;')+f.t[j:]
# a page: the name of the app in small capitals, a large thin title
i,j=f.part('component Page inherits','component RadioRow'); b=f.t[i:j]
def h(a,c):
    global b
    assert b.count(a)==1,(b.count(a),a[:80]); b=b.replace(a,c)
h('if !root.pane: RoundButton {','if !root.pane && Theme.tiles: TouchArea {\n        y: 28px; height: 46px; clicked => { Settings.back(); }\n        property <string> app: @tr("Settings");\n        Text { x: 20px; y: 18px; text: parent.app.to-uppercase(); color: Theme.on-surface; font-family: Theme.body; font-size: 14px; font-weight: 600; }\n    }\n    if !root.pane && !Theme.tiles: RoundButton {')
h('text: root.title; font-family: Theme.display; font-weight: 500; font-size: root.big; }','text: root.shown; font-family: root.font; font-weight: root.weight; font-size: root.big; }')
h('property <length> big: root.pane ? 28px : 34px;','property <string> shown: Theme.tiles ? root.title.to-lowercase() : root.title;\n    property <string> font: Theme.tiles ? Theme.light : Theme.display;\n    property <int> weight: Theme.tiles ? 300 : 500;\n    property <length> big: root.pane ? 28px : Theme.tiles ? 50px : 34px;')
h('y: root.pane ? 28px : 74px; height: root.pane ? 64px : 52px; vertical-alignment: center;\n        text: root.title; color: Theme.on-surface; font-family: Theme.display; font-weight: 500;','y: root.pane ? 28px : Theme.tiles ? 62px : 74px; height: root.pane ? 64px : Theme.tiles ? 64px : 52px; vertical-alignment: center;\n        text: root.shown; color: Theme.on-surface; font-family: root.font; font-weight: root.weight;')
f.t=f.t[:i]+b+f.t[j:]
# Wallpaper & home: the colours only, the rest of Material is not in use
f.g('        Header { text: @tr("Color style"); }\n','        if Tiles.on: SwitchItem { first: true; last: true; label: @tr("Light scrolling"); detail: @tr("What was drawn once is only moved. Turn it off to compare the frame rate"); on: Theme.keep; toggled(v) => { Sys.pref("tiles_keep", v ? 1 : 0); } }\n        if !Tiles.on: VerticalLayout { spacing: 2px;\n        Header { text: @tr("Color style"); }\n')
f.g('''            clicked => { Style.set-icon-pack(i); }
        }
''','''            clicked => { Style.set-icon-pack(i); }
        }
        }
''')
f.g('border-radius: s.selected ? 22px : 34px;','border-radius: Theme.tiles ? 0px : s.selected ? 22px : 34px;')
f.g('width: 52px; height: 52px; border-radius: 26px; clip: true;\n                    Rectangle { x: 0; y: 0; width: 52px; height: 26px; background: s.primary; }','width: Theme.tiles ? 68px : 52px; height: self.width; border-radius: Theme.tiles ? 0px : 26px; clip: true; background: s.primary;\n                    Rectangle { x: 0; y: 0; width: 52px; height: 26px; background: s.primary; }')
f.g('background: Sys.wifi-on ? Theme.primary-container : Theme.container-high;','background: Theme.tiles ? transparent : Sys.wifi-on ? Theme.primary-container : Theme.container-high;')
f.g('Text { x: 24px; height: parent.height; text: @tr("Use Wi-Fi"); color: Sys.wifi-on ?','Text { x: Theme.tiles ? 8px : 24px; height: parent.height; text: @tr("Use Wi-Fi"); color: Theme.tiles ? Theme.on-surface : Sys.wifi-on ?')
f.g('Switch { x: parent.width - 76px; on: Sys.wifi-on;','Switch { x: parent.width - (Theme.tiles ? 68px : 76px); on: Sys.wifi-on;')
f.save()

f=F('shell/ui/screens.slint')
# ---- the panel: four square keys, two words, plain notifications, a bar of colour
f.g('''    border-radius: ta.pressed ? 18px : (root.on && root.wide < 0.5 ? 20px : self.height / 2);
    background: root.on ? Theme.primary : Theme.container-high;
''','''    border-radius: Theme.tiles ? 0px : ta.pressed ? 18px : (root.on && root.wide < 0.5 ? 20px : self.height / 2);
    background: root.on ? Theme.primary : Theme.tiles && ta.pressed ? Theme.container-highest : Theme.container-high;
    // sideways the keys are too low for a name
    property <bool> low: root.height < 60px;
    if Theme.tiles: Icon { x: root.low ? (root.width - 22px) / 2 : 7px; y: root.low ? (root.height - 22px) / 2 : 7px; d: root.glyph; size: 22px; tint: root.on ? Theme.on-primary : Theme.on-surface; }
    if Theme.tiles && !root.low: Text {
        x: 8px; y: parent.height - self.height - 5px; width: parent.width - 10px; wrap: word-wrap;
        text: root.label.to-uppercase(); color: root.on ? Theme.on-primary : Theme.on-surface; font-family: Theme.body; font-size: 10px; font-weight: 500;
    }
''')
f.g('''    property <length> ic: min(44px, root.height - 12px);
    Rectangle {
''','''    property <length> ic: min(44px, root.height - 12px);
    Rectangle {
        visible: !Theme.tiles;
''')
f.g('    if root.la > 0: VerticalLayout {','    if root.la > 0 && !Theme.tiles: VerticalLayout {')
f.g('''    property <length> pad: 14px;
    property <length> gap: root.short ? 6px : 8px;
    property <bool> short:''','''    property <length> pad: Theme.tiles ? 0px : 14px;
    property <length> gap: Theme.tiles ? 3px : root.short ? 6px : 8px;
    property <bool> short:''')
f.g('    property <int> nbig: 2;\n','    property <int> nbig: Theme.tiles ? 0 : 2;\n')
f.g(' - root.gap)) : 56px;\n    property <length> ty: root.short ? 78px : 90px;',' - root.gap)) : Theme.tiles ? 62px : 56px;\n    property <length> ty: Theme.tiles ? 52px : root.short ? 78px : 90px;')
f.g('background: Style.amoled ? Theme.container-low : Theme.container-low.mix(','background: Theme.tiles ? Theme.surface : Style.amoled ? Theme.container-low : Theme.container-low.mix(')
f.g('''    Text {
        x: 20px; y: 22px;
        text: Sys.time;
''','''    if Theme.tiles: Text { x: 12px; y: 28px; text: Settings.modem-operator; color: Theme.on-surface; font-family: Theme.body; font-size: 13px; }
    if Theme.tiles: Text { x: root.width - self.width - 12px; y: 28px; text: (Sys.has-battery ? Sys.battery + "%    " : "") + Sys.dt[2] + "/" + Sys.dt[1]; color: Theme.on-surface; font-family: Theme.body; font-size: 13px; }
    Text {
        visible: !Theme.tiles;
        x: 20px; y: 22px;
        text: Sys.time;
''')
f.g('''    Text {
        x: 21px; y: 60px; width: root.cw - 150px - 25px;''','''    Text {
        visible: !Theme.tiles;
        x: 21px; y: 60px; width: root.cw - 150px - 25px;''')
# edit and power come with the other keys, at the sides of the handle; the settings are a word under them
f.g('x: root.cw - 150px; y: 28px; icon: Icons.edit; fill: Theme.container-high;','visible: !Theme.tiles || root.ee > 0.9;\n        x: Theme.tiles ? 2px : root.cw - 150px; y: Theme.tiles ? root.list-y - 40px : 28px; icon: Icons.edit; fill: Theme.tiles ? transparent : Theme.container-high;')
f.g('x: root.cw - 102px; y: 28px; icon: Icons.power; fill: Theme.container-high;','visible: !Theme.tiles || root.ee > 0.9;\n        x: Theme.tiles ? root.cw - 46px : root.cw - 102px; y: Theme.tiles ? root.list-y - 40px : 28px; icon: Icons.power; fill: Theme.tiles ? transparent : Theme.container-high;')
f.g('''    RoundButton {
        x: root.cw - 54px; y: 28px; icon: Icons.gear-f; fill: Theme.container-high;''','''    if !Theme.tiles: RoundButton {
        x: root.cw - 54px; y: 28px; icon: Icons.gear-f; fill: Theme.container-high;''')
f.g('property <length> big-bottom: root.sl-y + bright.height + 32px;','property <length> big-bottom: root.sl-y + bright.height + (Theme.tiles ? 42px : 32px);')
f.g('''            HorizontalLayout {
                height: 40px;
                padding-left: 8px;
                Text { text: Sys.notifications.length == 0 ?''','''            if Theme.tiles: HorizontalLayout {
                height: 44px;
                PanelWord { visible: Sys.notifications.length > 0; icon: Icons.close; label: @tr("Clear all"); clicked => { Shell.clear-notifications(); } }
                Rectangle { horizontal-stretch: 1; }
                PanelWord { icon: Icons.gear-f; label: @tr("All settings"); clicked => { Shell.controls-open = false; Settings.open-page(""); Shell.open-app("settings", root.width - 54px, 30px, 44px); } }
            }
            if !Theme.tiles: HorizontalLayout {
                height: 40px;
                padding-left: 8px;
                Text { text: Sys.notifications.length == 0 ?''')
f.g('''component QsEditor inherits Rectangle {
''','''// A sign and a word in capitals, a key without a shape
component PanelWord inherits Rectangle {
    in property <string> icon;
    in property <string> label;
    callback clicked();
    width: w.preferred-width + 34px;
    Icon { x: 4px; d: root.icon; size: 20px; tint: pw.pressed ? Theme.primary : Theme.on-surface; }
    w := Text { x: 28px; text: root.label.to-uppercase(); color: pw.pressed ? Theme.primary : Theme.on-surface; font-family: Theme.body; font-size: 12px; font-weight: 600; }
    pw := TouchArea { clicked => { root.clicked(); } }
}

component QsEditor inherits Rectangle {
''')
f.g('''    Rectangle {
        y: parent.height - 30px; height: 30px;
        Rectangle { width: 40px; height: 4px; border-radius: 2px; background: Theme.on-surface-variant.with-alpha(0.5); }''','''    Rectangle {
        y: parent.height - self.height; height: Theme.tiles ? 22px : 30px; background: Theme.tiles ? Theme.primary : transparent;
        Rectangle { width: 40px; height: 4px; border-radius: 2px; background: Theme.tiles ? Theme.on-primary : Theme.on-surface-variant.with-alpha(0.5); }''')
# a notification: a square of colour, the time at the right, no card
f.g('background: nt.pressed && abs(root.dx) < 6px ? Theme.container-highest : Theme.container-high;','background: nt.pressed && abs(root.dx) < 6px ? Theme.container-highest : Theme.tiles ? transparent : Theme.container-high;')
f.g('''            x: 14px; y: 18px; width: 40px; height: 40px; border-radius: 20px;
            background: root.item.android ? Theme.tertiary-container : Theme.primary-container;
            Icon { d: root.item.glyph; size: 22px; tint: root.item.android ?''','''            x: Theme.tiles ? 4px : 14px; y: 18px; width: 40px; height: 40px; border-radius: Theme.tiles ? 0px : 20px;
            background: root.item.android && !Theme.tiles ? Theme.tertiary-container : Theme.primary-container;
            Icon { d: root.item.glyph; size: 22px; tint: root.item.android && !Theme.tiles ?''')
f.g('''            Text { text: "· " + root.item.time;''','''            if Theme.tiles: Rectangle { horizontal-stretch: 1; }
            Text { text: (Theme.tiles ? "" : "· ") + root.item.time;''')
f.g('''font-size: 13px; vertical-alignment: center; }
            Rectangle { }
        }''','''font-size: 13px; vertical-alignment: center; }
            if !Theme.tiles: Rectangle { }
        }''')
f.g('x: 66px; y: 14px; width: root.tw; height: 22px;','x: 66px; y: 14px; width: Theme.tiles ? root.width - 70px : root.tw; height: 22px;')
f.g('''            x: parent.width - 48px; y: 14px; width: 36px; height: 36px; border-radius: 18px;
            background: xa.pressed ? Theme.state-pressed : Theme.container-highest;''','''            x: parent.width - (Theme.tiles ? 36px : 48px); y: Theme.tiles ? 36px : 14px; width: 36px; height: 36px; border-radius: 18px;
            background: xa.pressed ? Theme.state-pressed : Theme.tiles ? transparent : Theme.container-highest;''')
f.g('background: Style.amoled ? #000000 : transparent;\n    if !Style.amoled: Image {','background: Style.amoled && !Theme.tiles ? #000000 : transparent;\n    if !Style.amoled || Theme.tiles: Image {')
f.save()
f=F('shell/ui/main.slint')
f.g(': !Shell.app-open) ? Style.wp-ink',': !Shell.app-open) ? (Tiles.on && !Tiles.glass ? Theme.on-surface : Style.wp-ink)')
f.g('time-a: 1 - self.q; pct-a: self.q;','time-a: Theme.tiles ? 1 : 1 - self.q; pct-a: Theme.tiles ? 0 : self.q;')
f.save()

# ---- colours: the phone's own, from its blue on
f=F('shell/src/style.rs')
i,j=f.part('pub const LUMIA: [(&str, u32); 15] = [','fn lumia(')
f.t=f.t[:i]+'''pub const LUMIA: [(&str, u32); 20] = [
'''+''.join(f'    ("{n}", 0x{c}),\n' for n,c in (('Cyan','1ba1e2'),('Cobalt','0050ef'),('Indigo','6a00ff'),('Violet','aa00ff'),('Pink','f472d0'),('Magenta','d80073'),('Crimson','a20025'),('Red','e51400'),('Orange','fa6800'),('Amber','f0a30a'),('Yellow','e3c800'),('Brown','825a2c'),('Olive','6d8764'),('Steel','647687'),('Mauve','76608a'),('Taupe','87794e'),('Lime','a4c400'),('Green','60a917'),('Emerald','008a00'),('Teal','00aba9')))+'''];

'''+f.t[j:]
f.g('let on = if lum > 140.0 {','let on = if lum > 140.0 && !t.get_tiles() {')
f.g('    black_surfaces(t);\n}\n','''    black_surfaces(t);
    if t.get_tiles() {
        t.set_primary_container(hex(c));
        t.set_on_primary_container(on);
        t.set_secondary_container(hex(0x333333));
        t.set_on_secondary_container(on);
        t.set_container_high(hex(0x1f1f1f));
        t.set_container_highest(hex(0x333333));
        t.set_on_surface_variant(hex(0x999999));
    }
}
''')
f.g('let light = !black && wallpaper_light(ui, wp);','let light = (!black || t.get_tiles()) && wallpaper_light(ui, wp);')
f.g('''                secondary: hex(0x000000),
                tertiary: mix(*c, 0xffffff, 0.45),''','''                secondary: hex(if ui.global::<Theme>().get_tiles() { *c } else { 0 }),
                tertiary: if ui.global::<Theme>().get_tiles() { hex(*c) } else { mix(*c, 0xffffff, 0.45) },''')
f.save()

f=F('shell/src/ctl_style.rs')
f.g('''    g.set_scheme(c.scheme);
    crate::style::apply(ui, is_dark(c.theme_mode) || crate::style::is_black(c.scheme), c.wallpaper, c.palette, c.scheme);
''','''    // the live tiles have colours of their own, none from the wallpaper
    let tiles = tiles_on(st);
    ui.global::<Theme>().set_tiles(tiles);
    let scheme = if tiles { crate::style::AMOLED } else { c.scheme };
    g.set_scheme(scheme);
    crate::style::apply(ui, is_dark(c.theme_mode) || crate::style::is_black(scheme), c.wallpaper, c.palette, scheme);
''')
f.g('    g.set_palette(c.palette);\n    g.set_scheme(c.scheme);\n','    g.set_palette(c.palette);\n')
f.g('fn sync_dark_toggle(','''fn tiles_on(st: &State) -> bool {
    st.store.data.prefs.get("p_tiles").is_some_and(|v| v == "1")
}

fn sync_dark_toggle(''')
f.g('if stringify!($field) == "wallpaper" {','if stringify!($field) == "wallpaper" && !tiles_on(&s) {')
f.save()

f=F('shell/src/ctl_tiles.rs')
f.g('''        "tiles" => g.set_on(v != 0),
''','''        "tiles" => {
            g.set_on(v != 0);
            // the colours and the square look follow, once it is saved
            if ui.global::<crate::Theme>().get_tiles() != (v != 0) {
                let w = ui.as_weak();
                let _ = slint::invoke_from_event_loop(move || {
                    if let (Some(ui), Some(st)) = (w.upgrade(), crate::controller::shared()) {
                        crate::ctl_style::apply_from(&ui, &st.borrow());
                    }
                });
            }
        }
        "tiles_keep" => ui.global::<crate::Theme>().set_keep(v != 0),
''')
f.save()

# ---- the new words in Indonesian
f=F('translations/id/LC_MESSAGES/cheip-shell.po')
f.t=f.t.rstrip('\n')+'\n'
for k,v in {'All settings':'Semua setelan','Light scrolling':'Geser ringan','What was drawn once is only moved. Turn it off to compare the frame rate':'Yang sudah digambar cuma dipindah. Matikan untuk membandingkan fps-nya'}.items():
    if f'msgid "{k}"' not in f.t: f.t+=f'\nmsgid "{k}"\nmsgstr "{v}"\n'
f.save()

# ---- every other round corner; what is a circle stays one
import glob
n=0
for p in sorted(glob.glob('shell/ui/*.slint')+glob.glob('apps/*/ui/*.slint')):
    if p.split('/')[-1] in ('theme.slint','detox.slint','games.slint','tower.slint'): continue
    out=[]
    for l in open(p,encoding='utf-8').read().split('\n'):
        def flat(m):
            global n
            k,v=m.group(1),m.group(2).strip()
            d=re.fullmatch(r'([\d.]+)px',v)
            w=re.search(r'\bwidth: ([\d.]+)px; height: ([\d.]+)px;',l)
            circle='height: self.width;' in l or 'width: self.height;' in l or re.search(r'(width|size|ring|ic|\bs|\bm|\br) / 2$',v) or (d and w and w[1]==w[2] and float(w[1])==2*float(d[1]))
            if 'Theme.tiles' in v or 'Theme.r-' in v or circle or (d and float(d[1])<7): return m.group(0)
            n+=1
            return f'{k}: Theme.tiles ? 0px : {v};'
        out.append(re.sub(r'(?<![\w-])(border-(?:(?:top|bottom)-(?:left|right)-)?radius): ([^;{}]+);',flat,l))
    open(p,'w',encoding='utf-8').write('\n'.join(out))
print('OK gaya tile,', n, 'sudut')
