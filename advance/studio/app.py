#!/usr/bin/python3
"""Interactive front end to scripts/lab.py. Only local Qt and CPU drawing."""
import argparse, csv, math, os, subprocess, sys, tempfile, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
os.chdir(ROOT)
TEST='--offscreen-test' in sys.argv
if TEST:os.environ['QT_QPA_PLATFORM']='offscreen'
if TEST or not os.environ.get('XDG_RUNTIME_DIR'):
    _xdg=tempfile.TemporaryDirectory(prefix='nbv-qt-')
    os.environ['XDG_RUNTIME_DIR']=_xdg.name
from PyQt5.QtWidgets import (QApplication,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QGridLayout,
    QCheckBox,QComboBox,QPushButton,QListWidget,QListWidgetItem,QLabel,QSpinBox,QSlider,QLineEdit,
    QFileDialog,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QSizePolicy,QFrame)
from PyQt5.QtGui import QDesktopServices,QColor,QIcon,QPainter,QPixmap
from PyQt5.QtCore import Qt,QTimer,QUrl,QSize,QLockFile
import lab
from common import read,encode,digest,sha,dump,stamp
from scene import Scene,font,pen,scan,START
import numpy as np

SAVE=Path('review/studio')
SAVE.mkdir(parents=True,exist_ok=True)
qss="""
* {font: 13px "Noto Sans CJK SC"; color:#1d3c52;}
QMainWindow, QWidget#root {background:#edf2f5;}
QWidget#top {background:#102b41;}
QWidget#top QLabel {color:#afccda;}
QWidget#top QLabel#title {color:#f5f9fb;font-size:19px;font-weight:600;}
QLabel#runlabel {color:#61e2ca;background:#133e4f;border:1px solid #285060;
                padding:3px 10px;border-radius:10px;font-size:12px;}
QFrame#card {background:white;border:1px solid #d9e4ea;border-radius:8px;}
QLabel#h {font-size:15px;font-weight:600;color:#143246;}
QLabel#soft {color:#688194;font-size:12px;}
QLabel#state {color:#0d7066;font-weight:500;}
QLabel#error {color:#a94c16;}
QLabel#unit {color:#376278;font-weight:bold;}
QLabel#badge {color:#137e70;font-weight:600;background:#e0f5f0;border-radius:4px;padding:4px 8px;}
QCheckBox {spacing:4px;}
QCheckBox:disabled,QCheckBox:unchecked:disabled {color:#9db0bf;}
QCheckBox::indicator,QListWidget::indicator {height:14px;width:14px;}
QPushButton {background:#f7fafa;border:1px solid #cbdbe3;padding:4px 10px;
             border-radius:5px;color:#2c5268;font-size:13px;}
QPushButton:hover {background:#e5f2f1;border-color:#86c3bf;color:#117c74;}
QPushButton:pressed {background:#bce2de;}
QPushButton:disabled {color:#9fb0bb;background:#f3f6f7;border-color:#e2eaee;}
QPushButton#primary {background:#087f73;border:none;color:white;font-size:15px;font-weight:600;padding:8px;}
QPushButton#primary:hover {background:#066c64;}
QPushButton#primary:disabled {background:#a8bec4;}
QSpinBox,QComboBox,QLineEdit {background:white;border:1px solid #cbdce4;padding:4px 6px;
                                border-radius:4px;selection-background-color:#077972;min-height:19px;}
QSpinBox::up-button,QSpinBox::down-button {width:20px;border:0;background:#ebf2f5;}
QSpinBox::up-arrow {image:url(studio/up.svg);height:8px;width:10px;}
QSpinBox::down-arrow {image:url(studio/down.svg);height:8px;width:10px;}
QSpinBox::up-button:hover,QSpinBox::down-button:hover {background:#cfe8ed;}
QComboBox::drop-down {background:#edf4f7;border:none;width:19px;}
QComboBox::down-arrow {image:url(studio/down.svg);height:8px;width:10px;}
QSpinBox:focus,QComboBox:focus,QLineEdit:focus {border-color:#37a59d;}
QSpinBox:disabled,QComboBox:disabled,QLineEdit:disabled {background:#f6f8fa;color:#91a5b4;}
QComboBox QAbstractItemView {background:white;selection-background-color:#00796c;}
QListWidget {background:white;border:none;outline:none;alternate-background-color:#f3f7fa;}
QListWidget::item {height:26px;padding-left:4px;border-radius:3px;}
QListWidget::item:selected {background:#e1f4f0;color:#106861;}
QListWidget::item:hover {background:#ecf5f6;}
QTableWidget {background:white;alternate-background-color:#f7fafb;border:none;outline:0;
             selection-background-color:#ddf4ed;selection-color:#14554f;}
QTableWidget::item {padding:0 5px;border:none;}
QHeaderView::section {font-size:12px;font-weight:500;background:#eff4f7;color:#4c6b7e;
             border:0px;border-bottom:1px solid #dde6ec;padding:4px;}
QScrollBar:vertical {background:#eaf0f4;border-radius:5px;width:10px;}
QScrollBar::handle:vertical {background:#afc6cf;border-radius:4px;min-height:20px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QSlider::groove:horizontal {height:5px;border-radius:2px;background:#d9e6ed;}
QSlider::sub-page:horizontal {height:5px;border-radius:2px;background:#24a999;}
QSlider::handle:horizontal {height:14px;width:14px;margin:-5px 0;
                           border-radius:7px;border:1px solid #ceeeea;background:#0d8477;}
"""
INFO={
    'R2':'通行余量与上界筛选','TBSc':'三维触须评分','Contour':'轮廓间隙','Dual':'双尺度方向','Hand':'入口探视后转向',
    'U1':'等角扫描 · 1 mm','D1':'双尺度 · 1 mm','D1B':'扫描与剩余进给','Area':'整臂间隙面积',
    'Lift':'缩短轴向投影探视','Flat':'同姿态平移对照','Plane':'点云截面','VisualWork':'点云功 · 视觉目标',
    'P0':'开题方法','Q8':'分位轮廓','R4':'主动探视','Cycle':'角缺口探视','MaxRay':'测点停止','Servo':'图像居中'}
STATUS={'success':'抵达','contact':'接触','budget':'帧耗尽','feed_cap':'进给耗尽','no_path':'未找到路径',
        'no_endpoint':'无可选端点','uncertified':'余量未证','no_candidate':'无候选','gate':'入口停机','stop':'主动停止'}
MODEL={'pcc':'连续弧','joint':'万向节'}
def lift_list(*args):
    row=QHBoxLayout();row.setSpacing(8)
    for o in args:
        if isinstance(o,int):row.addStretch(o)
        elif isinstance(o,tuple):row.addWidget(*o)
        else:row.addWidget(o)
    return row
def frame(name='card',axis=QVBoxLayout,margin=12,gap=8):
    card=QFrame();card.setObjectName(name);lay=axis(card)
    lay.setSpacing(gap);lay.setContentsMargins(margin,margin,margin,margin)
    return card,lay
def label(text,key=''):
    l=QLabel(text);l.setObjectName(key);return l
def btn(title,slot,key='',tip=''):
    b=QPushButton(title);b.setObjectName(key);b.clicked.connect(slot)
    b.setCursor(Qt.PointingHandCursor);b.setToolTip(tip);return b
def cb(title,state=True):
    b=QCheckBox(title);b.setChecked(state);b.setCursor(Qt.PointingHandCursor);return b
def choices(names):
    box=QComboBox()
    for v in names:box.addItem(v)
    return box
def number(start,stop,value,unit=''):
    x=QSpinBox();x.setRange(start,stop);x.setValue(value);x.setAlignment(Qt.AlignCenter)
    x.setKeyboardTracking(False);x.setSuffix(unit);return x
def junction(seed,n,width,d,roll):
    # A deliberately accessible editor, distinct from the registered generators.
    rng=lab.random.Random(seed);theta=rng.uniform(-math.pi,math.pi)
    a=math.radians(roll)
    plates=list(lab.plate(8,width,d*math.cos(theta),d*math.sin(theta),0))
    for i in range(n):
        s=(i+1)/n
        y=139 if n==1 else 139+138*i/(n-1)
        yaw=rng.uniform(-a,a)
        x=d*math.cos(theta)-24*s*s*math.sin(theta)
        z=d*math.sin(theta)+24*s*s*math.cos(theta)
        x0,_,z0=[x,0,z]@np.asarray(lab.rotated(yaw)).T
        plates.extend(lab.plate(y,max(24,width+4),x0,z0,yaw))
    plates+=[lab.box(0,448,0,265,4,265,tag='back')]
    return dict(kind='turn',seed=seed,n=n+1,width=width,geom=plates)
def mklogo():
    icon=QPixmap(40,40);icon.fill(Qt.transparent)
    p=QPainter(icon);p.setRenderHint(QPainter.Antialiasing)
    for j,(x,y) in enumerate([(6,31),(7,23),(12,17),(20,16),(27,13),(31,6)]):
        p.setBrush(QColor('#60e1c6' if j<5 else '#ffc179'));p.setPen(pen('#0a2c3c',1))
        p.drawEllipse(x-5,y-5,11,11)
    p.end();return icon

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('蛇形臂 · 三维选向实验室')
        self.setWindowIcon(QIcon(mklogo()))
        self.resize(1352,862);self.job=None;self.params=[];self.logfile=None;self.output=None
        self.imported=None;self.items=[];self.trace=None;self.selected=set(['R2','TBSc','Contour'])
        self.opts=lab.choices();self.world=None;self.spec=None;self.timer=QTimer(self);self.player=QTimer(self)
        self.timer.timeout.connect(self.poll);self.player.timeout.connect(self.nextframe)
        self.loading=False;self.setup();self.layers();self.generate();self.loadChoices();self.enable()
    def setup(self):
        page=QWidget();page.setObjectName('root');self.setCentralWidget(page)
        stack=QVBoxLayout(page);stack.setContentsMargins(0,0,0,0);stack.setSpacing(0)
        top,head=frame('top',QHBoxLayout,10,13);head.setContentsMargins(19,7,20,7)
        pic=label('');pic.setPixmap(mklogo());head.addWidget(pic)
        head.addWidget(label('蛇形臂 · 三维选向实验室','title'));head.addSpacing(13)
        head.addWidget(label('主动末端视觉   /   未知环境下的前进方向选择'));head.addStretch()
        head.addWidget(label('Ø 60 mm     全长 500 mm     合偏折 ≤ 25°'));head.addSpacing(10)
        head.addWidget(label('本地仿真','runlabel'));stack.addWidget(top)
        main=QHBoxLayout();main.setContentsMargins(15,14,15,13);main.setSpacing(13);stack.addLayout(main,1)
        left,panel=frame(margin=14,gap=7);left.setFixedWidth(293);main.addWidget(left)
        self.editable=[]
        self.family=choices(['错位方孔','方管与横向侵入','偏心入口后转向','导入自定义几何'])
        self.load=btn('导入',self.readGeometry,tip='读取 geom 数组。几何只供独立传感器和运动监测使用。')
        self.save=btn('保存',self.saveGeometry,tip='将当前实体写入 review/studio 中的 JSON')
        panel.addLayout(lift_list(label('环境参数','h'),1,self.load,self.save))
        panel.addWidget(self.family);self.editable.extend([self.family,self.load])
        grid=QGridLayout();grid.setVerticalSpacing(5);grid.setHorizontalSpacing(7)
        self.num=number(0,12,5);self.width0=number(24,200,76,' mm');self.off=number(0,100,15,' mm')
        self.rot=number(0,180,17,' °');self.seed=number(0,2147483647,40102)
        self.fields=[self.num,self.width0,self.off,self.rot,self.seed]
        self.names=[label(z) for z in ['障碍数量','孔宽','偏置上限','旋转幅值','随机种子']]
        for k,(name,item) in enumerate(zip(self.names,self.fields)):
            grid.addWidget(name,k,0)
            if k<4:grid.addWidget(item,k,1,1,2)
            else:
                grid.addWidget(item,k,1)
                b=btn('+1',lambda:self.seed.setValue((self.seed.value()+1)%2147483648));b.setFixedWidth(40)
                grid.addWidget(b,k,2);self.editable.append(b)
            item.valueChanged.connect(self.generate)
        grid.setColumnStretch(1,1);grid.setColumnMinimumWidth(0,85)
        panel.addLayout(grid)
        self.note=label('','soft');self.note.setWordWrap(True);self.note.setMinimumHeight(36)
        panel.addWidget(self.note);panel.addSpacing(3)
        self.model=choices(['连续弧 · 五段','万向节 · 五节','两种本体同场'])
        self.editable+=[self.model]
        panel.addLayout(lift_list(label('本体与方法','h'),1,self.model))
        self.search=QLineEdit();self.search.setPlaceholderText('查找方法或缩写');self.search.setClearButtonEnabled(True)
        self.list=QListWidget();self.list.setAlternatingRowColors(True);self.list.setMinimumHeight(78)
        self.clear0=btn('清空',lambda:self.setMethods([]))
        panel.addLayout(lift_list((self.search,1),self.clear0));panel.addWidget(self.list,1)
        self.nlabels=label('','soft');self.nlabels.setMinimumWidth(150)
        self.presets=btn('常用',lambda:self.setMethods(['R2','Contour','TBSc']))
        panel.addLayout(lift_list(self.nlabels,1,self.presets))
        self.launch=btn('运行独立仿真',self.start,'primary')
        panel.addWidget(self.launch)
        foot=label('结果另存到 review/lab，不并入论文统计。','soft')
        foot.setAlignment(Qt.AlignCenter);panel.addWidget(foot)
        self.editable+=[self.list,self.clear0,self.presets]
        right=QVBoxLayout();right.setSpacing(10);main.addLayout(right,1)
        maincard,lay=frame(margin=10,gap=7);right.addWidget(maincard,5)
        self.scene=Scene()
        self.truth=cb('真值仅供评估',False);self.cone=cb('视锥');self.cloud=cb('深度点')
        views=[btn(name,lambda _,j=i:self.scene.reset(j)) for i,name in enumerate(['全景','跟随','俯视','正视'])]
        lay.addLayout(lift_list(*views,1,self.truth,self.cone,self.cloud))
        lay.addWidget(self.scene,1)
        self.play=btn('播放',self.toggle)
        self.prev=btn('‹',lambda:self.move(-1),tip='上一帧');self.next_=btn('›',lambda:self.move(1),tip='下一帧')
        self.slider=QSlider(Qt.Horizontal)
        self.index=label('0 / 0','unit');self.index.setMinimumWidth(59);self.index.setAlignment(Qt.AlignCenter)
        self.stat=label('拖动旋转  ·  滚轮缩放  ·  右键平移','soft')
        self.stat.setMinimumWidth(254)
        lay.addLayout(lift_list(self.play,self.prev,self.next_,(self.slider,1),self.index,self.stat))
        self.table=QTableWidget();self.table.setColumnCount(8);self.table.setMinimumHeight(78)
        self.table.setHorizontalHeaderLabels(['方法','模型','终止原因','末端 Y / mm','新增 ROI / pp','关节量 / rad','绳程和 / mm','峰值 / °'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setShowGrid(False);self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide();self.table.verticalHeader().setDefaultSectionSize(27)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setMinimumSectionSize(71)
        self.table.horizontalHeader().setHighlightSections(False)
        self.tracebtn=btn('详细回放 ↗',lambda:self.open('index.html'))
        self.pairbtn=btn('配对回放 ↗',lambda:self.open('pair.html'))
        self.sheet=btn('结果表 ↗',lambda:self.open('summary.csv'))
        self.results=btn('打开试跑',self.openTrial)
        self.editable+=[self.results]
        bottom,data=frame(margin=10,gap=6)
        right.addWidget(bottom,2)
        self.hint=label('选择参数后运行。可从此处打开已保存的试跑。','state')
        self.hint.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        data.addLayout(lift_list(label('试跑记录','h'),(self.hint,1),self.results,self.tracebtn,self.pairbtn,self.sheet))
        data.addWidget(self.table,1)
        bottom.setMinimumHeight(148);bottom.setMaximumHeight(248)
        self.model.currentIndexChanged.connect(self.loadChoices)
        self.family.currentIndexChanged.connect(self.generate)
        self.search.textChanged.connect(self.filterMethods)
        self.list.itemChanged.connect(self.updateChoices)
        self.table.currentCellChanged.connect(self.loadFrame)
        self.slider.valueChanged.connect(self.draw)
        for button in [self.cone,self.cloud,self.truth]:button.toggled.connect(self.layers)
        self.playbar=[self.play,self.prev,self.next_,self.slider]
    def noteStatus(self,desc,error=False):
        self.hint.setObjectName('error' if error else 'state')
        self.hint.setText(desc);self.hint.setToolTip(desc)
        self.hint.style().unpolish(self.hint);self.hint.style().polish(self.hint)
        if error:print(stamp(),desc,flush=True)
    def layers(self,*_):
        self.scene.cone=self.cone.isChecked();self.scene.show_truth=self.truth.isChecked()
        self.scene.cloud=self.cloud.isChecked();self.scene.update()
    def resetRecords(self):
        self.pause();self.items=[];self.trace=None;self.output=None;self.data=[]
        self.table.setRowCount(0);self.slider.setRange(0,0)
        self.stat.setText('拖动旋转  ·  滚轮缩放  ·  右键平移');self.index.setText('0 / 0')
        self.truth.setChecked(False);self.scene.setFrame(None)
    def generate(self,*_):
        if self.loading:return
        self.resetRecords()
        fam=self.family.currentIndex()
        n,w,d,r,s=[x.value() for x in self.fields]
        self.names[0].setText(['隔板数量','横管数量','远孔数量','实体数量'][fam])
        self.names[1].setText(['方孔边长','管道净宽','入口宽度','孔宽'][fam])
        self.names[2].setText(['偏置上限','侵入上限','入口偏心','偏置'][fam])
        if fam<2:
            self.world=lab.create(['plates','ribs'][fam],s,n,w,d,r)
            msg=['每件隔板厚 4 mm，相同种子下添加隔板保留原有孔位。',
                 '净宽按侵入前计算。斜杆绕轴转动，穿过管壁的部分仍计入实体。'][fam]
        elif fam==2:
            self.world=junction(s,n,w,d,r)
            msg='入口前缘 Y = 6 mm，另设 %d 个远孔，每个边长为 %d mm。'%(n,w+4)
        else:
            self.world=self.imported;msg='用导入按钮选择包含 geom 的文件。'
            if self.world is not None:msg='已读取 %d 个实体。更改种子只改变控制器随机流。'%len(self.world['geom'])
        if fam!=3 and w<60 and (n>0 or fam!=0):msg='小于 60 mm。正对过孔将受限，仍可保留这一负对照。'
        self.note.setText(msg)
        if fam==3:
            self.names[0].setText('记录取自文件')
            for label in self.names[1:4]:label.setText('文件几何')
        for i in range(4):
            self.fields[i].setVisible(fam!=3)
            self.names[i].setVisible(fam!=3)
        self.scene.setEntities(self.world['geom'] if self.world else [])
        self.noteStatus('新场景仅供探索，运行后点击下方任一方法回放。')
        self.enable()
    def readGeometry(self,*_):
        path,_=QFileDialog.getOpenFileName(self,'导入几何',str(SAVE),'几何文件 (*.json *.json.gz)')
        if path:self.importFile(Path(path))
    def importFile(self,path):
        try:
            obj=read(path)
            if not isinstance(obj,dict):raise ValueError('输入应包含 geom 字段')
            self.imported=lab.check_world(dict(geom=obj.get('geom')))
            self.family.setCurrentIndex(3);self.generate()
            self.noteStatus('已读取 '+str(path.name))
        except Exception as e:self.noteStatus(str(e),True)
    def saveGeometry(self,*_):
        # Restrict program writes to the supplementary data directory.
        if self.world is None:return
        fp=SAVE/('world-'+sha(encode(self.world))[:14]+'.json')
        dump(fp,self.world);self.noteStatus('几何已保存至 '+str(fp))
        return fp
    def modelKeys(self):
        return [['pcc'],['joint'],['pcc','joint']][self.model.currentIndex()]
    def setMethods(self,pool):
        self.selected=set(pool);self.loadChoices()
    def loadChoices(self,*_):
        self.list.blockSignals(True)
        self.subset={}
        pool=set.union(*(set(self.opts[model]) for model in self.modelKeys()))
        self.selected.intersection_update(pool)
        ordered=[s for s in INFO if s in pool]+sorted(pool-set(INFO))
        self.list.clear()
        for k in ordered:
            models=[MODEL[m] for m in self.modelKeys() if k in self.opts[m]]
            show=k+('   '+INFO[k] if k in INFO else '')
            if len(models)<len(self.modelKeys()):show+='  ·  '+models[0]
            x=QListWidgetItem(show);x.setData(Qt.UserRole,k)
            x.setToolTip('，'.join(models)+'  /  '+'，'.join(sorted({self.opts[m][k][0] for m in self.modelKeys() if k in self.opts[m]})))
            x.setFlags(x.flags()|Qt.ItemIsUserCheckable);x.setCheckState(Qt.Checked if k in self.selected else Qt.Unchecked)
            self.list.addItem(x)
        self.list.blockSignals(False);self.filterMethods();self.updateChoices()
    def filterMethods(self,*_):
        s=self.search.text().strip().lower()
        for j in range(self.list.count()):
            x=self.list.item(j);x.setHidden(s not in x.text().lower())
    def updateChoices(self,item=None):
        if item is not None and item.data(Qt.UserRole) in self.subset:
            k=item.data(Qt.UserRole);self.subset.pop(k)
            self.list.blockSignals(True)
            item.setText(k+('   '+INFO[k] if k in INFO else ''));item.setToolTip('勾选全部适用本体')
            self.list.blockSignals(False)
        self.selected=set();self.params=[]
        for j in range(self.list.count()):
            x=self.list.item(j)
            if x.checkState()!=Qt.Checked:continue
            k=x.data(Qt.UserRole);self.selected.add(k)
            for m in self.modelKeys():
                if k in self.opts[m] and (k not in self.subset or m in self.subset[k]):self.params.append(m+':'+k)
        self.nlabels.setText('已选 %d 法 · 共 %d 次闭环'%(len(self.selected),len(self.params)))
        self.nlabels.setToolTip('\n'.join(self.params))
        self.enable()
    def enable(self):
        ready=self.job is None
        for x in self.editable:x.setEnabled(ready)
        for j,x in enumerate(self.fields):x.setEnabled(ready and (self.family.currentIndex()!=3 or j==4))
        self.save.setEnabled(self.world is not None)
        self.launch.setEnabled(ready and self.world is not None and bool(self.params))
        self.launch.setText('运行独立仿真' if ready else '仿真与校验中…')
        for x in [self.tracebtn,self.sheet]:x.setEnabled(ready and bool(self.items))
        self.pairbtn.setEnabled(ready and len(self.items)>1)
        for x in self.playbar:x.setEnabled(bool(self.trace))
        for x in (self.cloud,self.truth):x.setEnabled(bool(self.trace))
    def start(self,*_):
        if not self.launch.isEnabled():return
        self.resetRecords()
        n,w,d,r,s=[x.value() for x in self.fields];i=self.family.currentIndex()
        args=['--seed',str(s),'--model',['pcc','joint','both'][self.model.currentIndex()],'--methods']+self.params
        if i<2:
            args+=['--family',['plates','ribs'][i],'--counts',str(n),'--widths',str(w),'--offset',str(d),'--roll',str(r)]
        else:
            fp=self.saveGeometry()
            args+=['--geometry',str(fp)]
        code=[]
        for x in self.params:
            m,k=x.split(':');name=self.opts[m][k][0]
            code.append(digest(Path('data',name,'run.json')))
        recipe=dict(software=digest(lab.__file__),args=args,world=self.world,configs=code)
        name='studio-'+sha(encode(recipe))[:16]
        self.savelock=QLockFile(str(SAVE/(name+'.lock')));self.savelock.setStaleLockTime(0)
        if not self.savelock.tryLock(0):
            self.noteStatus('同一参数正在另一窗口运行，请稍后再试。',True);self.enable();return
        self.exp=lab.LAB/name;self.plan=SAVE/(name+'.json')
        self.logfile=SAVE/(name+'.log');self.noteStatus('正在启动仿真与独立复核…')
        try:
            dump(self.plan,recipe)
            cmd=[sys.executable,'-u','scripts/lab.py','--name',name]+args
            env=dict(os.environ,PYTHONPATH=str(ROOT/'scripts'),PYTHONDONTWRITEBYTECODE='1')
            with self.logfile.open('wb') as f:self.job=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
            self.timer.start(350);self.enable()
        except Exception as e:
            self.savelock.unlock();self.job=None;self.enable();self.noteStatus(str(e),True)
    def poll(self):
        code=self.job.poll()
        text=self.logfile.read_text(errors='replace').splitlines()
        if code is None:
            completed=sum(s.startswith('trial') for s in text)
            self.noteStatus('已核对 %d / %d 次闭环　·　%s'%(completed,len(self.params),self.exp.name))
            return
        self.timer.stop();self.job=None;self.savelock.unlock()
        if code==0:self.showTrial(self.exp)
        else:
            msg=text[-1] if text else '空日志'
            if 'initial condition' in str(text):msg='初始状态与几何冲突'
            self.noteStatus('未完成，'+msg+'　见 '+str(self.logfile),True)
            self.enable()
    def openTrial(self,*_):
        folder=QFileDialog.getExistingDirectory(self,'选择含 summary.csv 的试跑子目录',str(lab.LAB))
        if folder:self.showTrial(Path(folder))
    def showTrial(self,folder):
        try:
            folder=Path(folder).resolve()
            if folder.parent!=lab.LAB.resolve():raise ValueError('只读 review/lab 下的试跑子目录')
            if folder.is_symlink():raise ValueError('请打开真实目录')
            # Only load data belonging to a completed local simulation.
            for line in (folder/'hashes.sha256').read_text().splitlines():
                h,name=line.split('  ',1);p=folder/name;p.resolve().relative_to(folder)
                if p.is_symlink() or h!=digest(p):raise ValueError('校验失败 '+str(p.name))
            labset=read(folder/'experiment.json');worlds=labset['worlds']
            with (folder/'summary.csv').open() as f:rows=list(csv.DictReader(f))
            if not rows or len(rows)!=len(labset['policies'])*len(worlds):raise ValueError('试跑未完成')
            for r in rows:
                p=(folder/r['raw']).resolve();p.relative_to(folder)
                if digest(p)!=r['sha']:raise ValueError('精简记录校验错误')
            self.resetRecords();self.output=folder;self.data=rows;self.spec=labset
            self.items=[(folder/q['raw']).resolve() for q in rows]
            self.table.blockSignals(True);self.table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                cells=[row['tag'],MODEL[row['model']],STATUS.get(row['status'],row['status'])]
                if len(worlds)>1:cells[0]=row['scene'][-2:]+' · '+cells[0]
                cells+=['%.2f'%float(row[k]) for k in ['y_mm','gain_pp','q_rad','cables_mm','peak_deg']]
                for j,value in enumerate(cells):
                    itm=QTableWidgetItem(value);itm.setTextAlignment(Qt.AlignCenter)
                    if j==2:itm.setForeground(QColor('#007564' if int(row['success']) else '#b5342c' if int(row['risk']) else '#995a0d'))
                    itm.setToolTip(row['scene']+' · '+row['tag']+' / '+row['status']+'\n'+row['raw'])
                    self.table.setItem(i,j,itm)
            self.table.blockSignals(False)
            self.noteStatus('%d 条记录已核验　·　选择方法逐帧检查'%len(rows))
            self.table.setCurrentCell(0,0);self.table.selectRow(0)
            self.enable()
        except Exception as e:
            self.table.blockSignals(False);self.noteStatus(str(e),True);self.enable()
            if TEST:raise
    def open(self,key):
        if not self.output:return
        i=self.table.currentRow()
        q=QUrl.fromLocalFile(str(self.output/key))
        if i>=0:
            scene=self.data[i]['scene']
            lab1=self.items[i].name.split('.')[0]
            if key=='index.html':q.setQuery('scene=%s&method=%s&tick=%d&view=tip'%(scene,lab1,min(self.slider.value(),len(self.trace['steps'])-1)))
            if key=='pair.html':
                other=next((p.name.split('.')[0] for j,p in enumerate(self.items) if self.data[j]['scene']==scene and i!=j),lab1)
                q.setQuery('scene=%s&left=%s&right=%s&view=tip&jump=fork'%(scene,lab1,other))
        if not TEST:QDesktopServices.openUrl(q)
        return q.toString()
    def loadFrame(self,i,*_):
        if i<0 or not self.items:return
        t=self.slider.value();self.pause()
        row=self.data[i];path=self.items[i]
        scene=int(row['scene'][-2:])-1
        world=self.spec['worlds'][scene];self.scene.setEntities(world['geom'])
        if self.spec['worlds'] and (self.world is None or world['geom']!=self.world['geom'] or
                                    self.seed.value()!=self.spec['parameter_seed']):
            self.loading=True;self.imported=dict(geom=world['geom'])
            self.family.setCurrentIndex(3)
            self.seed.setValue(self.spec['parameter_seed']);self.loading=False;self.world=self.imported
            self.note.setText('已载入 %d 个实体。切换环境可编辑新场景。'%len(world['geom']))
            for j in range(4):
                self.fields[j].hide();self.names[j].hide()
            for tag in list(MODEL)+['both']:
                types={p0['model'] for p0 in self.spec['policies']}
                if (types==set(MODEL) and tag=='both') or types=={tag}:
                    self.model.setCurrentIndex(['pcc','joint','both'].index(tag));break
            self.setMethods([p0['tag'] for p0 in self.spec['policies']])
            self.list.blockSignals(True)
            for j in range(self.list.count()):
                it=self.list.item(j);key=it.data(Qt.UserRole)
                if key not in self.selected:continue
                ms=[a['model'] for a in self.spec['policies'] if a['tag']==key]
                if set(ms)!={m for m in self.modelKeys() if key in self.opts[m]}:
                    it.setText(it.text()+' · '+MODEL[ms[0]])
                    it.setToolTip('与已加载的选择相同。取消后重新勾选将恢复全部本体。')
                    self.subset[key]=ms
            self.list.blockSignals(False);self.updateChoices()
        full=path.with_name(path.name[:-8]+'.full.json.gz')
        self.trace=read(full)
        self.frames=list(self.trace['steps'])
        last=self.frames[-1];ex=last.get('execution') or []
        if ex and 'stop' in ex[-1]:
            # There is no new exposure at the monitor's stop pose.
            self.frames.append(dict(state=ex[-1]['stop'],seen=last['seen'],monitor=True))
        if abs(float(row['y_mm'])-self.frames[-1]['state']['tip'][1])>1e-6:raise ValueError('最后位姿与终态不一致')
        self.slider.blockSignals(True);self.slider.setRange(0,len(self.frames)-1)
        self.slider.setValue(min(t,len(self.frames)-1));self.slider.blockSignals(False)
        self.enable();self.draw()
    def draw(self,*_):
        if not self.trace:return
        k=self.slider.value();i=self.table.currentRow();row=self.data[i];fr=self.frames[k]
        tag=row['tag']+'  ·  '+MODEL[row['model']]
        st=fr['state']
        details='Y %.1f mm    |    进给 %.1f mm    |    峰值 %.1f°'%(st['tip'][1],st['feed'],st['max_deg'])
        if fr.get('monitor'):details='执行监测截停   ·   无新曝光    |    Y %.1f mm'%st['tip'][1]
        self.scene.setFrame(fr,[f['state']['tip'] for f in self.frames[:k+1]],tag,details)
        self.index.setText('%d / %d'%(k+1,len(self.frames)))
        self.prev.setEnabled(k>0);self.next_.setEnabled(k+1<len(self.frames))
        self.stat.setText('ROI %.1f%%   ·   本帧 %s   ·   绳位 %.2f mm'%(fr['seen']/self.trace['summary']['roi_total']*100,
            '无曝光' if 'new' not in fr else '+%d'%fr['new'] if k else '初始',st['peak_mm']))
    def move(self,delta):
        self.pause();self.slider.setValue(self.slider.value()+delta)
    def pause(self):
        self.player.stop();self.play.setText('播放')
    def nextframe(self):
        if self.slider.value()>=self.slider.maximum():self.pause()
        else:self.slider.setValue(self.slider.value()+1)
    def toggle(self):
        if self.player.isActive():self.pause();return
        if self.slider.value()>=self.slider.maximum():self.slider.setValue(0)
        self.player.start(300);self.play.setText('暂停')
    def closeEvent(self,e):
        if self.job is not None:
            self.noteStatus('正在核验本次闭环，日志写完后可关闭窗口。');e.ignore()
        else:e.accept()

def check(window,app):
    def pic(name):
        app.processEvents();shot=window.grab()
        assert not shot.isNull() and shot.save('figures/'+name+'.png')
        print(stamp(),name,shot.width(),shot.height(),flush=True)
    def run():
        assert window.world and window.launch.isEnabled()
        window.family.setCurrentIndex(1);assert len(window.scene.rods)==window.num.value()
        window.family.setCurrentIndex(2);window.off.setValue(10);window.rot.setValue(21)
        lab.check_world(window.world);assert len(window.scene.faces)>12
        fp=window.saveGeometry();geom=window.world['geom']
        window.importFile(fp);assert window.world['geom']==geom and not window.num.isEnabled()
        window.family.setCurrentIndex(0);window.seed.setValue(94671)
        window.off.setValue(13);window.rot.setValue(17);window.num.setValue(3)
        window.width0.setValue(72);window.model.setCurrentIndex(2)
        window.setMethods(['R2','TBSc','Dual','U1'])
        assert len(window.params)==6
        assert not window.truth.isChecked() and not window.truth.isEnabled()
        window.search.setText('三维触须');assert sum(not window.list.item(i).isHidden() for i in range(window.list.count()))==1
        window.search.clear()
        pic('studio-edit')
        window.launch.click();assert window.job is not None
        QTimer.singleShot(1000,observe)
    def observe():
        if window.job is not None:QTimer.singleShot(1000,observe);return
        assert len(window.items)==6 and not window.truth.isChecked(),window.hint.text()
        for i,row in enumerate(window.data):
            window.table.setCurrentCell(i,0)
            assert window.trace['summary']['status']==row['status']
            window.slider.setValue(window.slider.maximum())
            assert abs(window.scene.state['tip'][1]-float(row['y_mm']))<=1.e-8
            assert row['tag'] in window.open('index.html') and 'right=' in window.open('pair.html')
        window.table.setCurrentCell(0,0);window.slider.setValue(8)
        assert window.scene.depth is not None and len(window.scene.depth[1])>80
        window.truth.setChecked(True);window.scene.reset(0)
        window.toggle();assert window.player.isActive();window.pause()
        pic('studio')
        window.scene.reset(1);window.truth.setChecked(False)
        window.slider.setValue(10);window.resize(1150,730);pic('studio-detail')
        window.showTrial(window.output)
        assert not window.truth.isChecked() and window.scene.frame is not None
        tested=window.output;extra=lab.LAB/'qa-0'
        if (extra/'hashes.sha256').exists():
            window.showTrial(extra)
            assert len(window.params)==len(window.data)
            i=next(j for j,m in enumerate(window.data) if m['status']=='contact')
            window.table.setCurrentCell(i,0);window.slider.setValue(window.slider.maximum())
            assert window.scene.frame.get('monitor') and window.scene.depth is None
            assert window.scene.show_truth is False
            window.scene.reset(1);pic('studio-stop')
            print('PASS',stamp(),'terminal contact, no exposure at execution stop',window.output)
        print('PASS',stamp(),'editor geometry reload, six comparison runs, UI, full trajectories, depth, view links',tested)
        QTimer.singleShot(0,app.quit)
    QTimer.singleShot(50,run)
    def deadline():
        print('timeout',flush=True);app.exit(2)
    QTimer.singleShot(900000,deadline)
def main():
    cli=argparse.ArgumentParser(description='离线三维选向实验台')
    cli.add_argument('--offscreen-test',action='store_true',help='无屏幕运行界面与真实仿真自检')
    cli.add_argument('--open',metavar='DIR',type=Path,help='打开 review/lab 中含 summary.csv 的一个试跑子目录')
    arg=cli.parse_args()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app=QApplication([sys.argv[0]]);app.setStyle('Fusion');app.setStyleSheet(qss)
    def exception(exc,value,tb):
        traceback.print_exception(exc,value,tb)
        app.exit(1)
    sys.excepthook=exception
    window=Window()
    if not TEST:
        size=app.primaryScreen().availableGeometry().size()
        window.resize(min(1352,max(1030,size.width()-28)),min(862,max(697,size.height()-68)))
    window.show()
    if arg.open:window.showTrial(arg.open)
    if TEST:check(window,app)
    return app.exec_()
if __name__=='__main__':sys.exit(main())
