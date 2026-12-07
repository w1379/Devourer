# 吞食者 / The Devourer

[在作品官网观看静帧、短片与 360° 全景 · View the gallery](https://w1379.com/works/devourer/)

从 Blender 空场景造一座外径 50,000 公里的钢铁大环，看它从南极套住地球，再沿主缆跟拍一节运送海水和矿石的货舱。这里收录了大环、行星、采掘设备和摄影机的 Python 源码，以及重建场景用的材质输入。场景以地心为原点，北极朝 +Z，1 个 Blender 单位代表 1,000 公里。

The Devourer is a procedural Blender interpretation of Liu Cixin’s short story *The Devourer*. Build an editable freight carrier, or assemble the entire orbital ring, Earth, cable network and four animated shots from source.

![被俘的地球。群山般的钢铁环壁围住地球，采掘缆从内肩延伸至行星表面。](docs/gallery/captive-earth.webp)

| 南极入环 | 大西洋货运线 | 阿法尔大裂解 |
| :---: | :---: | :---: |
| ![从推进器一侧回看地球，环缘上可见蓝色尾流](docs/gallery/south-polar-ingress.webp) | ![H01 货舱沿主缆行驶，左侧是地球，右侧是环壁](docs/gallery/freight-line.webp) | ![东非黄昏的地表裂带中透出熔光](docs/gallery/afar-fracture.webp) |

全环、入环和阿法尔取自制作静帧，货运线取自修订版 04 的第 90 帧 Cycles 原始曝光。预览所用的影像资料见[素材署名](THIRD_PARTY.md)。

## 先造一节货舱

以下命令均在仓库根目录用 PowerShell 运行。将第一行指向你的 Blender 5.2 可执行文件。这个例子只需 Blender。

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P source/build_carrier.py
```

打开 `output/H01_Carrier.blend` 即可绕着货舱观察壳板、管路和夹持组件。场景中摆放的是按项目比例缩放的集合实例，三个原型网格保留在文件里，可在 Outliner 的 Blender File 视图中找到。主缆、运转的夹轮和沿线厂区在下方的完整场景中。

## 重建大环和地球

完整场景使用 Blender 5.2 和 Python 3.11 或更高版本。45 份已处理的贴图及高度数据随库提供。准备命令从 NASA 下载 124.5 MiB 的 8K 星空图，并按清单校验全部 46 份输入。首次完成后可以离线重建。

```powershell
python tools/prepare.py
& $blender -b --factory-startup --python-exit-code 1 -P source/build.py
```

打开仓库根目录生成的 `Devourer.blend`。在 `01  |  Photographs` 里查看大环、地球和采掘缆，在 `Film 04  |  Atlantic haulage` 里把时间线拖到第 90 帧，可以近看 H01 的锁口钢缆和卸载泊位。场景 `05  |  The Devourer · picture edit` 将 07 南极入环、04 货运线、06 食缘、01 被俘的地球接成一段无声剪辑，每镜 6 秒，总长 24 秒、30 帧/秒。

要在本机拍一张全环检查图，可降低分辨率和采样。结果在 `stills/01_The_Captive_Earth.png`。更换 `DEV_SHOTS` 可选择编号 1–10 的其他摄影机。

```powershell
$env:DEV_SHOTS = '1'
$env:DEV_PCT = '8'
$env:DEV_SAMPLES = '2'
& $blender -b Devourer.blend --python-exit-code 1 -P source/render.py
```

## 从哪里改模型

| 想改的部位 | 源码入口 |
| --- | --- |
| 环体剖面、钢铁山脉和断错的装甲台地 | [大环几何](source/ring.py) · [装甲地貌](source/plate_provinces.py) · [跨地形工业设施](source/continental_works.py) |
| 环面城市和夜间灯网 | [城市场景](source/urban_fabric.py) · [夜光材质](source/imperial_lights.py) · [灯网图集生成器](source/atlas_city_generator.py) |
| 地球、断层高差和火山灰 | [地球](source/earth.py) · [断层网格](source/fault_mesh.py) · [地表沉积与灰羽](source/tectonic_ash.py) |
| 采掘网络、H01 主缆和货舱 | [跨距与货舱原型](source/harvest.py) · [货运镜头组装](source/freight_take.py) · [钢缆与夹轮](source/freight_rope.py) · [沿弧长行车](source/freight_motion.py) |
| 机位、入环运动和四镜头剪辑 | [摄影机](source/cinematography.py) · [入环修订](source/opening_revision.py) · [剪辑组装](source/director_scene.py) |
| Quest 双目全景 | [Blender 分块摄影](source/quest_stereo.py) · [上下眼图合成](source/quest_pack.py) |

## 复建核验

2026-12-02 使用 Blender 5.2.5 LTS 从空场景生成完整模型，重新打开并与制作原件对照。十个静帧机位的坐标、焦距和出图尺寸一致。04 镜头保留 16.96 公里外径的主缆、125 公里捻距、28 道锁口和八只夹轮，切点前后货舱仍以约 1 公里/帧行驶。场景中 45 个从文件读入的图像数据块均已打包。按上方命令用 Cycles 渲出了 491 × 319 的全环检查图。独立货舱示例也已回读，共有三个原型网格、57,366 个顶点。

## 来源与许可

文学设定出自刘慈欣的短篇小说《吞食者》。本项目为独立的三维场景创作。原创 Python 代码及配套说明采用 [MIT 许可证](LICENSE)。贴图、卫星观测与预览涉及的作者、数据和条款见[素材署名](THIRD_PARTY.md)。每份场景输入的文件名、字节数和 SHA-256 见[输入清单](manifests/textures.json)。
