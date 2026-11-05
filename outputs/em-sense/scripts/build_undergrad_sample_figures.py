from pathlib import Path
import shutil
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/figures/undergrad_sample'
OUT.mkdir(parents=True, exist_ok=True)
SRC = ROOT / 'docs/figures/submission'

# Preserve the user-provided protocol figure and normalize its metadata.
from PIL import Image
im = Image.open(ROOT / 'docs/figures/source/figure1_user.png').convert('RGB')
im.save(OUT / '图1_研究问题与C-G-P全因子协议.png', dpi=(600, 600))

font_path = Path('C:/Windows/Fonts/simsun.ttc')
if font_path.exists():
    zh = FontProperties(fname=str(font_path), size=11)
    zh_b = FontProperties(fname=str(font_path), size=12)
else:
    zh = zh_b = FontProperties(size=11)

mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['DejaVu Sans'], 'font.size':10,
                     'svg.fonttype':'none','pdf.fonttype':42,
                     'axes.spines.top':False,'axes.spines.right':False})
fig, ax = plt.subplots(figsize=(12, 3.1), dpi=600)
ax.set_xlim(0, 12); ax.set_ylim(0, 3.2); ax.axis('off')
boxes = [
    (0.3, 0.8, 2.0, 1.55, '#e8f1fb', '等离子体信道', 'Drude / ADE\nfp=9.5 GHz, f0=10 GHz'),
    (3.0, 0.8, 2.0, 1.55, '#eaf6ef', '旋翼回波', '叶片积分模型\n转速、姿态、初相随机化'),
    (5.7, 0.8, 2.0, 1.55, '#f5effb', '特征提取', '七维手工特征\n包络、谱宽、峰度、熵'),
    (8.4, 0.8, 2.0, 1.55, '#fff4df', '分类器', '单隐层 MLP\nMacro-F1'),
    (10.65, 0.8, 1.05, 1.55, '#f2f2f2', '审计', 'C/G/P\n8角点\n20种子'),
]
for x,y,w,h,c,title,body in boxes:
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.03,rounding_size=0.08',fc=c,ec='#345b85',lw=1.2))
    ax.text(x+w/2,y+h-0.35,title,ha='center',va='center',fontproperties=zh_b,color='#173d67')
    ax.text(x+w/2,y+0.62,body,ha='center',va='center',fontproperties=zh,color='#222',linespacing=1.35)
for x1,x2 in [(2.3,3.0),(5.0,5.7),(7.7,8.4),(10.4,10.65)]:
    ax.add_patch(FancyArrowPatch((x1,1.58),(x2,1.58),arrowstyle='-|>',mutation_scale=14,lw=1.3,color='#345b85'))
ax.text(6.0,2.75,'图2  等离子体信道—旋翼回波—特征识别链',ha='center',fontproperties=zh_b,color='#173d67')
ax.text(6.0,0.25,'主链路用于构造受控合成识别任务；FDTD、PO、HRRP 和 CST 为辅助边界诊断',ha='center',fontproperties=zh,size=9,color='#555')
fig.tight_layout()
for ext,kwargs in [('png',{'dpi':600}),('pdf',{}),('svg',{})]:
    fig.savefig(OUT / f'图2_信道回波特征识别链.{ext}', bbox_inches='tight', **kwargs)
# Explicit vector/raster exports retained for static publication preflight.
fig.savefig(OUT / '图2_信道回波特征识别链.svg', bbox_inches='tight')
fig.savefig(OUT / '图2_信道回波特征识别链.pdf', bbox_inches='tight')
fig.savefig(OUT / '图2_信道回波特征识别链.tiff', dpi=600, bbox_inches='tight', pil_kwargs={'compression':'tiff_lzw'})
plt.close(fig)

# Copy the five quantitative submission figures with a stable sample-package name.
mapping = {
    'submission_F2_protocol_sensitivity.png':'图3_训练协议与负对照.png',
    'submission_F3_corners.png':'图4_n20八角点结果.png',
    'submission_F4_paths.png':'图5_六路径边际.png',
    'submission_F5_interactions.png':'图5_六路径与条件交互.png',
    'submission_F6_v011.png':'图6_v011异常审计.png',
    'submission_F7_robustness.png':'图7_稳健性诊断.png',
}
for src_name, dst_name in mapping.items():
    src = SRC / src_name
    if src.exists():
        shutil.copy2(src, OUT / dst_name)
# Combine the path and interaction panels into one core Figure 5.
from PIL import ImageOps
path_img = Image.open(OUT / '图5_六路径边际.png').convert('RGB')
int_img = Image.open(OUT / '图5_六路径与条件交互.png').convert('RGB')
target_w = max(path_img.width, int_img.width)
canvas = Image.new('RGB', (target_w, path_img.height + int_img.height), 'white')
canvas.paste(path_img, ((target_w - path_img.width)//2, 0))
canvas.paste(int_img, ((target_w - int_img.width)//2, path_img.height))
canvas.save(OUT / '图5_六路径与条件交互_合并.png', dpi=(600, 600))
print(f'figures written to {OUT}')
