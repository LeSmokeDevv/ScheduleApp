import json,os,re,datetime,threading,zipfile,html,shutil
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color,Rectangle,RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp,sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.switch import Switch
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import get_color_from_hex as H

try:
    import pytesseract
    from PIL import Image as PILImage
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

Window.softinput_mode='below_target'
Window.clearcolor=(0,0,0,1)

TH={
'Графит':dict(c1='#2e2e32',c2='#040405',tx='#f2f2f2',ac='#c9c9cf',on='#111111',cd=(1,1,1,.09),glass=(1,1,1,0.1)),
'Серебро':dict(c1='#f1f1f5',c2='#9b9ba5',tx='#151515',ac='#333338',on='#ffffff',cd=(0,0,0,.08),glass=(0,0,0,0.05)),
'Океан':dict(c1='#0f2027',c2='#2c5364',tx='#ffffff',ac='#7fd1ff',on='#06222f',cd=(1,1,1,.12),glass=(1,1,1,0.15)),
'Закат':dict(c1='#ff7e5f',c2='#5b1a8c',tx='#ffffff',ac='#ffe0b2',on='#3b0a45',cd=(1,1,1,.16),glass=(1,1,1,0.2)),
'Мята':dict(c1='#134e5e',c2='#71b280',tx='#ffffff',ac='#d5fff0',on='#06302b',cd=(1,1,1,.14),glass=(1,1,1,0.15)),
'Неон':dict(c1='#0d0d0d',c2='#1a1a2e',tx='#e0e0e0',ac='#00ffcc',on='#000000',cd=(0,255,204,.1),glass=(0,255,204,0.1)),
'Космос':dict(c1='#1a0b2e',c2='#3b1e5c',tx='#e6d5ff',ac='#b388ff',on='#2a0d4a',cd=(179,136,255,.15),glass=(255,255,255,0.12)),
}
DN=['Понедельник','Вторник','Среда','Четверг','Пятница','Суббота','Воскресенье']
SH=['Пн','Вт','Ср','Чт','Пт','Сб','Вс']
BELLS=[['08:30','09:15'],['09:25','10:10'],['10:25','11:10'],['11:25','12:10'],['12:25','13:10'],['13:20','14:05'],['14:15','15:00']]

def tm(s):
    h,m=s.split(':'); return int(h)*60+int(m)

def di(h):
    h=h.strip().lower()
    for i in range(7):
        if h in (SH[i].lower(),DN[i].lower()): return i

def parse(s):
    d=[[] for _ in range(7)]; cur=None
    for ln in s.replace('\r','').split('\n'):
        ln=ln.strip()
        if not ln: continue
        h,sep,rest=ln.partition(':')
        i=di(h)
        if i is not None:
            cur=i
            items=[x for x in re.split(r'[,;]',rest)] if sep else []
        elif cur is None: continue
        else: items=[ln]
        for x in items:
            x=re.sub(r'^\d+[.)]\s*','',x.strip())
            if x: d[cur].append(x)
    return d

class Grad(FloatLayout):
    def __init__(self,c1,c2,**k):
        super().__init__(**k)
        tx=Texture.create(size=(1,2),colorfmt='rgba')
        tx.blit_buffer(bytes(int(v*255) for c in (H(c2),H(c1)) for v in c),colorfmt='rgba',bufferfmt='ubyte')
        tx.mag_filter='linear'
        with self.canvas.before: self.r=Rectangle(texture=tx)
        self.bind(pos=self.u,size=self.u)
    def u(self,*a): self.r.pos=self.pos; self.r.size=self.size

class Card(BoxLayout):
    def __init__(self,rgba,**k):
        super().__init__(**k)
        with self.canvas.before:
            Color(*rgba); self.r=RoundedRectangle(radius=[dp(20)])
        self.bind(pos=self.u,size=self.u)
    def u(self,*a): self.r.pos=self.pos; self.r.size=self.size

class ScheduleApp(App):
    def build(self):
        self.f=os.path.join(self.user_data_dir,'data.json')
        self.cfg={'done':False,'grade':'','theme':'Графит','show':True,'days':[[] for _ in range(7)],'bells':[list(x) for x in BELLS]}
        try: self.cfg.update(json.load(open(self.f,encoding='utf-8')))
        except Exception: pass
        self.tab='today'; self.sel=datetime.datetime.now().weekday(); self.tmp={'grade':'','mode':'manual'}
        self.root=FloatLayout(); self.render(); self.push()
        Clock.schedule_interval(self.tick,30)
        return self.root

    def t(self): return TH.get(self.cfg['theme'],TH['Графит'])
    
    def save(self):
        with open(self.f,'w',encoding='utf-8') as f:
            json.dump(self.cfg,f,ensure_ascii=False)
        self.export_to_downloads()

    def export_to_downloads(self):
        try:
            if 'ANDROID_ARGUMENT' in os.environ:
                downloads_path = '/storage/emulated/0/Download/ScheduleBackup'
            else:
                downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads', 'ScheduleBackup')
            os.makedirs(downloads_path, exist_ok=True)
            backup_file = os.path.join(downloads_path, 'schedule_backup.json')
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(self.cfg, f, ensure_ascii=False, indent=2)
        except Exception: pass

    def push(self):
        c=self.cfg; t=self.t()
        try:
            json.dump({'c1':t['c1'],'c2':t['c2'],'tx':t['tx'],'ac':t['ac'],'show':c['show'],'days':c['days'],'bells':c['bells'],'names':DN},open(os.path.join(self.user_data_dir,'widget.json'),'w',encoding='utf-8'),ensure_ascii=False)
            from jnius import autoclass
            A=autoclass('org.kivy.android.PythonActivity').mActivity
            I=autoclass('android.content.Intent'); CN=autoclass('android.content.ComponentName')
            i=I(); i.setComponent(CN(A.getPackageName(),'com.school.lox.ScheduleWidget')); i.setAction('com.school.lox.REFRESH'); A.sendBroadcast(i)
        except Exception: pass

    def tick(self,*a):
        self.push()
        if self.cfg['done'] and self.tab=='today': self.render()

    def go(self,k): self.tab=k; self.render()

    def L(self,txt,sz=16,b=False,c=None,**k):
        k.setdefault('halign','left')
        l=Label(text=txt,font_size=sp(sz),bold=b,color=c or H(self.t()['tx']),valign='middle',**k)
        l.bind(size=lambda w,s:setattr(w,'text_size',s)); return l

    def B(self,txt,cb,on=False,**k):
        t=self.t(); a=H(t['ac'])
        b=Button(text=txt,background_normal='',background_down='',background_color=(a[0],a[1],a[2],.95 if on else .16),color=H(t['on']) if on else H(t['tx']),font_size=sp(15),bold=on,**k)
        b.bind(on_release=cb); return b

    def col(self):
        sv=ScrollView(); bx=BoxLayout(orientation='vertical',spacing=dp(10),size_hint_y=None)
        bx.bind(minimum_height=bx.setter('height')); sv.add_widget(bx); return sv,bx

    def themes(self,cb):
        g=GridLayout(cols=2,spacing=dp(8),size_hint_y=None,height=dp(52)*4)
        for n in TH: g.add_widget(self.B(n,lambda *a,n=n:cb(n),self.cfg['theme']==n))
        return g

    def render(self):
        r=self.root; r.clear_widgets(); t=self.t()
        g=Grad(t['c1'],t['c2']); r.add_widget(g)
        b=BoxLayout(orientation='vertical',padding=[dp(14),dp(36),dp(14),dp(14)],spacing=dp(10)); g.add_widget(b)
        (self.main if self.cfg['done'] else self.setup)(b)

    def setup(self,b):
        c=self.cfg; sv,bx=self.col(); h=dict(size_hint_y=None,height=dp(30))
        bx.add_widget(self.L('Расписание уроков',28,True,size_hint_y=None,height=dp(52)))
        bx.add_widget(self.L('Ваш класс',15,**h))
        gi=TextInput(text=self.tmp['grade'],hint_text='Например 9А',multiline=False,size_hint_y=None,height=dp(46),font_size=sp(18))
        gi.bind(text=lambda w,v:self.tmp.__setitem__('grade',v)); bx.add_widget(gi)
        bx.add_widget(self.L('Как добавить расписание',15,**h))
        r=BoxLayout(size_hint_y=None,height=dp(48),spacing=dp(8))
        for k,n in (('manual','Вручную'),('clip','Из буфера'),('txt','TXT файл'),('photo','Фото')):
            r.add_widget(self.B(n,lambda *a,k=k:self.setm(k),self.tmp['mode']==k))
        bx.add_widget(r)
        if self.tmp['mode'] == 'txt':
            bx.add_widget(self.B('Выбрать TXT файл', self.load_txt, True, size_hint_y=None, height=dp(44)))
        elif self.tmp['mode'] == 'photo':
            bx.add_widget(self.B('Выбрать фото (OCR)', self.load_photo, True, size_hint_y=None, height=dp(44)))
        bx.add_widget(self.L('Формат буфера: по строке на день, например «Пн: Алгебра, Русский, Физика»',12,size_hint_y=None,height=dp(40)))
        r=BoxLayout(size_hint_y=None,height=dp(44)); r.add_widget(self.L('Время уроков и перемен',16))
        sw=Switch(active=c['show'],size_hint_x=None,width=dp(80)); sw.bind(active=lambda w,v:c.__setitem__('show',v)); r.add_widget(sw); bx.add_widget(r)
        bx.add_widget(self.L('Тема',15,**h)); bx.add_widget(self.themes(self.settheme))
        bx.add_widget(self.B('Готово',self.finish,True,size_hint_y=None,height=dp(54)))
        b.add_widget(sv)

    def setm(self,k): self.tmp['mode']=k; self.render()
    def settheme(self,n): self.cfg['theme']=n; self.save(); self.push(); self.render()

    def load_txt(self, *a):
        content = BoxLayout(orientation='vertical')
        fc = FileChooserListView(filters=['*.txt'])
        content.add_widget(fc)
        btn = Button(text='Загрузить', size_hint_y=None, height=dp(50))
        content.add_widget(btn)
        popup = Popup(title='Выберите TXT файл', content=content, size_hint=(0.9, 0.9))
        def load(instance):
            if fc.selection:
                try:
                    with open(fc.selection[0], 'r', encoding='utf-8') as f: text = f.read()
                    self.cfg['days'] = parse(text)
                    self.save(); self.push(); popup.dismiss(); self.render()
                except Exception as e: print("Ошибка:", e)
        btn.bind(on_release=load); popup.open()

    def load_photo(self, *a):
        if not OCR_AVAILABLE:
            Popup(title='Ошибка', content=Label(text='Установите pytesseract и Pillow'), size_hint=(0.8, 0.4)).open()
            return
        content = BoxLayout(orientation='vertical')
        fc = FileChooserListView(filters=['*.png', '*.jpg', '*.jpeg'])
        content.add_widget(fc)
        btn = Button(text='Распознать', size_hint_y=None, height=dp(50))
        content.add_widget(btn)
        popup = Popup(title='Фото расписания', content=content, size_hint=(0.9, 0.9))
        def process(instance):
            if fc.selection:
                try:
                    img = PILImage.open(fc.selection[0])
                    text = pytesseract.image_to_string(img, lang='rus')
                    self.cfg['days'] = parse(text)
                    self.save(); self.push(); popup.dismiss(); self.render()
                except Exception as e: print("Ошибка OCR:", e)
        btn.bind(on_release=process); popup.open()

    def finish(self,*a):
        c=self.cfg; c['grade']=self.tmp['grade'].strip() or 'Класс'
        if self.tmp['mode']=='clip':
            d=parse(Clipboard.paste() or '')
            if any(d): c['days']=d
        c['done']=True; self.tab='week' if self.tmp['mode']=='manual' else 'today'
        self.save(); self.push(); self.render()

    def status(self):
        c=self.cfg; n=datetime.datetime.now(); ls=c['days'][n.weekday()]
        if not ls: return 'Выходной — уроков нет',-1, ''
        if not c['show'] or not c['bells']: return 'Уроков сегодня: %d'%len(ls),-1, ''
        m=n.hour*60+n.minute
        for i,(s,e) in enumerate(c['bells'][:len(ls)]):
            a,z=tm(s),tm(e)
            if m<a: 
                next_subj = ls[i] if i < len(ls) else ''
                if i==0: return 'До 1 урока %d мин'%(a-m),-1, next_subj
                else: return 'Перемена · до %d урока %d мин'%(i+1,a-m),-1, next_subj
            if m<z: return '%d урок · до конца %d мин'%(i+1,z-m),i, ''
        return 'Уроки закончились',-1, ''

    def main(self,b):
        n=datetime.datetime.now()
        b.add_widget(self.L('%s · %s'%(DN[n.weekday()],self.cfg['grade']),24,True,size_hint_y=None,height=dp(46)))
        a=BoxLayout(orientation='vertical',spacing=dp(10)); b.add_widget(a)
        getattr(self,'tab_'+self.tab)(a)
        nav=BoxLayout(size_hint_y=None,height=dp(52),spacing=dp(6))
        for k,x in (('today','Сегодня'),('week','Неделя'),('bells','Звонки'),('set','Ещё')): nav.add_widget(self.B(x,lambda *z,k=k:self.go(k),self.tab==k))
        b.add_widget(nav)

    def tab_today(self,a):
        c=self.cfg; t=self.t(); st,cur,next_subj=self.status()
        cd=Card(t['glass'],size_hint_y=None,height=dp(90),padding=dp(16)) 
        cd.add_widget(self.L(st,19,True,c=H(t['ac'])))
        if next_subj: cd.add_widget(self.L(f"Следующий: {next_subj}", 14, c=H(t['tx'])))
        a.add_widget(cd)
        sv,bx=self.col(); ls=c['days'][datetime.datetime.now().weekday()]
        if not ls: bx.add_widget(self.L('Расписание на сегодня не указано',15,size_hint_y=None,height=dp(40)))
        for i,x in enumerate(ls):
            r=Card(t['glass'] if i!=cur else (*H(t['ac'])[:3],.3),size_hint_y=None,height=dp(56),padding=[dp(16),0],spacing=dp(8))
            r.add_widget(self.L(str(i+1),18,True,size_hint_x=None,width=dp(26))); r.add_widget(self.L(x,17))
            if c['show'] and i<len(c['bells']): r.add_widget(self.L(c['bells'][i][0]+'–'+c['bells'][i][1],13,size_hint_x=None,width=dp(100),halign='right'))
            bx.add_widget(r)
        a.add_widget(sv)

    def tab_week(self,a):
        r=BoxLayout(size_hint_y=None,height=dp(44),spacing=dp(4))
        for i in range(7): r.add_widget(self.B(SH[i],lambda *z,i=i:self.seld(i),self.sel==i))
        a.add_widget(r)
        ti=TextInput(text='\n'.join(self.cfg['days'][self.sel]),hint_text='Один урок на строку',font_size=sp(17)); ti.bind(text=self.edit); a.add_widget(ti)
        a.add_widget(self.B('Заменить всё из буфера обмена',self.fromclip,size_hint_y=None,height=dp(48)))

    def seld(self,i): self.sel=i; self.render()
    def edit(self,w,v):
        self.cfg['days'][self.sel]=[x.strip() for x in v.split('\n') if x.strip()]; self.save(); self.push()
    def fromclip(self,*a):
        d=parse(Clipboard.paste() or '')
        if any(d): self.cfg['days']=d; self.save(); self.push(); self.render()

    def tab_bells(self,a):
        c=self.cfg; r=BoxLayout(size_hint_y=None,height=dp(44)); r.add_widget(self.L('Показывать время',16))
        sw=Switch(active=c['show'],size_hint_x=None,width=dp(80)); sw.bind(active=lambda w,v:(c.__setitem__('show',v),self.save(),self.push())); r.add_widget(sw); a.add_widget(r)
        ti=TextInput(text='\n'.join('%s-%s'%(s,e) for s,e in c['bells']),hint_text='08:30-09:15',font_size=sp(17)); ti.bind(text=self.edb); a.add_widget(ti)
        bl=c['bells']; info=['После %d урока — перемена %d мин'%(i,tm(bl[i][0])-tm(bl[i-1][1])) for i in range(1,len(bl))]
        if info: a.add_widget(self.L('\n'.join(info),13,size_hint_y=None,height=dp(22*len(info)+8)))

    def edb(self,w,v):
        f=re.findall(r'(\d{1,2})[:.](\d{2})\s*[-–—]\s*(\d{1,2})[:.](\d{2})',v)
        self.cfg['bells']=[['%02d:%s'%(int(a),b),'%02d:%s'%(int(c),d)] for a,b,c,d in f]; self.save(); self.push()

    def tab_set(self,a):
        c=self.cfg; sv,bx=self.col(); h=dict(size_hint_y=None,height=dp(30))
        bx.add_widget(self.L('Класс',15,**h))
        gi=TextInput(text=c['grade'],multiline=False,size_hint_y=None,height=dp(46),font_size=sp(18)); gi.bind(text=lambda w,v:(c.__setitem__('grade',v),self.save())); bx.add_widget(gi)
        bx.add_widget(self.L('Тема (приложение и виджет)',15,**h)); bx.add_widget(self.themes(self.settheme))
        bx.add_widget(self.B('Добавить виджет на рабочий стол',self.pin,True,size_hint_y=None,height=dp(52)))
        bx.add_widget(self.B('Очистить расписание',self.clear,size_hint_y=None,height=dp(48)))
        a.add_widget(sv)

    def clear(self,*a):
        self.cfg['days']=[[] for _ in range(7)]; self.save(); self.push(); self.render()

    def pin(self,btn):
        try:
            from jnius import autoclass
            A=autoclass('org.kivy.android.PythonActivity').mActivity; CN=autoclass('android.content.ComponentName')
            autoclass('android.appwidget.AppWidgetManager').getInstance(A).requestPinAppWidget(CN(A.getPackageName(),'com.school.lox.ScheduleWidget'),None,None)
        except Exception: btn.text='Добавьте виджет «Расписание» с рабочего стола'

ScheduleApp().run()
