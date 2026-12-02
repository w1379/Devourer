# 作品与素材署名

文学设定出自刘慈欣的短篇小说《吞食者》。大环上的钢铁山地、货运设施、灾变地貌和镜头运动是本项目为三维场景制作的具体设计。仓库中的 MIT 许可适用于项目原创代码及配套说明。原作的文学权利及下列素材的使用条件由各自权利方保留。

## 地球与大环

| 场景输入 | 作者、来源与处理 |
| --- | --- |
| 地球日间地表和西亚高分辨率裁片 | Reto Stöckli / NASA Goddard Space Flight Center；NASA Earth Observatory 的 Blue Marble: Next Generation。场景对全球图缩采样，另对西亚分块裁切。[逐文件说明](source/earth-credits.md) |
| 地球的城市余光和环面夜光 | NASA’s Goddard Space Flight Center；2016 Black Marble，Suomi NPP / VIIRS。科学负责人 Miguel Román，图像处理 Joshua Stevens。大环灯网重排了内陆聚落形态，并添加虚构的轨道与港口。[城市图集署名](source/imperial-lights-credits.md) |
| 全球云量 `textures/Earth/clouds.jpg` | Solar System Scope，*Earth Clouds*，8K，依 CC BY 4.0 使用。原图转为灰度，用于云量、散射和表面起伏。再分发该贴图或其改作时请保留署名、来源、改动说明及许可链接。[原作](https://www.solarsystemscope.com/textures/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| 海岸、河道与退水海盆 | Made with Natural Earth。陆地与水系矢量用于海陆遮罩和河道。地形与海深影像由 Jesse Allen / NASA Earth Observatory 根据 British Oceanographic Data Centre 制作的 GEBCO 数据生成，本项目据此推演了淹没区、盐壳与海床。[Natural Earth 条款](https://www.naturalearthdata.com/about/terms-of-use/) · [NASA 地形与水深产品](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/topography-bathymetry-maps/) · [GEBCO_08 产品说明](https://www.bodc.ac.uk/data/hosted_data_systems/gebco_gridded_bathymetry_data/documents/gebco_08.pdf#page=10) · [GEBCO 数据条款](https://www.gebco.net/data-products/gridded-bathymetry/terms-of-use) |
| 局部天气和喷发云层 | 这些 MODIS 卫星影像按场景需要重新定位。里海云系取自 Joshua Stevens 制作的格陵兰海 MODIS 影像，数据来自 NASA EOSDIS LANCE 与 GIBS/Worldview。波斯湾气旋取自 Jacques Descloitres / MODIS Land Rapid Response Team / NASA GSFC 的 Isabel 观测。红海云街由 Joshua Stevens 使用 Terra/MODIS 数据制作。四幅火山云图取自 Jeff Schmaltz / MODIS Rapid Response Team / NASA GSFC 对 Puyehue–Cordón Caulle 的观测。[天气影像和原图](source/earth-credits.md) · [火山灰影像和原图](source/decline-credits.md) |
| 黎凡特的沉积与地表细节 | Mapzen Terrain Tiles / Joerd 和地区提供方。SRTM 与 GMTED2010 由 USGS 提供，ETOPO1 由 NOAA 提供，EU-DEM 采用欧盟资助的 Copernicus 数据。地形坡度与 Natural Earth 河道共同约束了淤泥、铁质沉积与盐壳。数据获取于 2026-12-01。[数据分区和使用条件](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) · [改作说明](source/decline-credits.md) |
| 玄武岩、裂谷和火山灰 | 项目绘制裂带和风场，玄武岩地表使用 Joshua Stevens / NASA Earth Observatory 根据 USGS Landsat 8 OLI 资料制作的利比亚 Haruj 火山区影像。[观测来源和处理](source/tectonic-ash-credits.md) |
| 铸钢板、货舱表皮和楼层灯窗 | 项目以程序绘制铸钢、浮雕、窗列及货舱表面。环面使用 VIIRS 的聚落夜光另见上表。[原始生成器](source/ring_assets/) |

NASA 影像的使用条件和署名按各产品及媒体指南执行。四幅 WebP 预览为本项目渲染画面的缩小版，画面内的地球、云层、星空与夜光沿用上述及下方署名。[NASA 媒体指南](https://www.nasa.gov/nasa-brand-center/images-and-media/)

## 星空

*Deep Star Maps 2020* 由 Ernie Wright / NASA/Goddard Space Flight Center Scientific Visualization Studio 制作，使用 Gaia DR2（ESA/Gaia/DPAC）、Hipparcos、Tycho 及其他星表。本项目使用天球坐标版 8K OpenEXR；准备脚本从 NASA 下载原件。场景在材质中调整方向和曝光。[NASA 产品、下载与完整致谢](https://svs.gsfc.nasa.gov/4851/)

## 输入与复建

已处理的地表、云层、材质图和两份高度数组可直接用于 Blender 建模。若要重新烘焙图集，`source/ring_assets/` 中的脚本使用 Pillow 和 NumPy，`source/fault_atlas.py` 另需 SciPy。城市灯网生成器接受 `--viirs` 指定 NASA Black Marble 原始全球灰度图。另一些观测处理脚本需要从 NASA、Natural Earth 或 Mapzen 获取上游输入。完整场景的常规构建直接读取这些步骤的既有输出。[全部场景输入及 SHA-256](manifests/textures.json)
