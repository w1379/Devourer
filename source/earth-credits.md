# 地球影像与数据署名

场景中的地球是依照小说情境制作的艺术重建。五张全球等距圆柱投影贴图分别控制地表颜色、原始海岸线、潮汐淹没区、云量和灾后夜光。三张局部卫星影像用来重建有真实几何起伏的天气系统，西亚低轨镜头另用两张区域细节贴图，十张贴图均嵌入 Blender 文件。坐标约定为北极朝 +Z，本初子午线朝世界 XY 平面方位角 −107°。

| 本地文件 | 来源与处理 |
| --- | --- |
| `earth-july.jpg` | NASA Earth Observatory，Reto Stöckli / NASA Goddard Space Flight Center。2004 年 7 月的 Blue Marble: Next Generation 全球地表与地形合成图，21,600 × 10,800 原图缩至 8,192 × 4,096。海水色和反射由材质单独调整。[产品说明](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/) · [产品下载](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-topography/) |
| `inland-night.png` | NASA Earth Observatory / NASA Goddard Space Flight Center。2016 年 Black Marble 灰度图源于 Suomi NPP 卫星的 VIIRS 观测。将 3 公里级产品降采样至 4,096 × 2,048，并按离岸距离压低原有灯光，以表现潮灾后的定居点。夜光强度会随太阳落入地平线淡入。[2016 年全球夜光产品](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/) · [科学与图像团队](https://svs.gsfc.nasa.gov/30876/) |
| `clouds.jpg` | Solar System Scope，Earth Clouds，8K。依据其发布说明，该系列参考了 NASA Blue Marble 和其他地球影像。将原图转换为灰度，材质根据云量生成散射覆盖度与微地形。署名许可为 Creative Commons Attribution 4.0 International。[Solar System Scope 原始纹理](https://www.solarsystemscope.com/textures/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `ocean-mask.png` | Made with Natural Earth。将 1:10m 全球陆地矢量转成海洋反射遮罩，白色表示开阔水面，黑色表示陆地。Natural Earth 矢量为公有领域数据。[Natural Earth 数据](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-land/) · [使用条款](https://www.naturalearthdata.com/about/terms-of-use/) |
| `tidal-lowlands.png` | 根据 NASA Earth Observatory 发布的 GEBCO 全球地形图与 Natural Earth 海岸线推演。对与开阔水域连通的低地降低反照率，在靠近赤道的纬度放宽高程限制，表现海水倒灌至三角洲、沿海平原和低洼盆地。淹水范围和浑水颜色为本作美术设定。[NASA 地形和海底地形数据](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/topography-bathymetry-maps/) · [GEBCO 数据使用条款](https://www.gebco.net/data_and_products/gridded_bathymetry_data/) |
| `caspian-front.png` | NASA Earth Observatory，Aqua / MODIS。选取拉布拉多海一次极地涡旋的中部与海上云街，将可见光反射率转成云层覆盖率及起伏，重建为里海上空的灾后锋面。天气系统的地点、朝向和云顶高度经过艺术调整。[Picturesque Clouds off Greenland](https://science.nasa.gov/earth/earth-observatory/picturesque-clouds-off-greenland-149759/) |
| `gulf-cyclone.png` | NASA Earth Observatory，Aqua / MODIS。提取 2003 年 9 月 14 日 Isabel 飓风眼墙、螺旋雨带和外围卷云的形态，并以 2 至 18.5 公里云顶几何重建为波斯湾的虚构气旋。[Hurricane Isabel](https://science.nasa.gov/earth/earth-observatory/hurricane-isabel-12128/) |
| `arabian-rainbands.png` | NASA Earth Observatory，Joshua Stevens；Terra / MODIS，NASA EOSDIS/LANCE 和 GIBS/Worldview。取美国东海岸外海的海洋积云云街局部，重建为灾后红海上空的破碎降水带。[Cloud Streets over the Atlantic](https://science.nasa.gov/earth/earth-observatory/cloud-streets-over-the-atlantic-145867/) |
| `west-asia-500m.jpg` | NASA Earth Observatory，Reto Stöckli / NASA Goddard Space Flight Center。裁切 2004 年 7 月 Blue Marble 的 500 m 全球拼图 C1 瓦片，范围为东经 25°–69°、北纬 16°–55°，以 Lanczos 降采样至 8,192 × 7,261。该图层只在低轨取景区域增补山脉、冲积扇、海岸和城市周边的卫星地表细节。[500 m 分块原图](https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography/july/world.topo.200407.3x21600x21600.C1.jpg) |
| `west-asia-shorelines.png` | Natural Earth 的 1:10m 陆地轮廓与 NASA Earth Observatory 的 GEBCO 区域地形数据。重新沿局部海岸提取连通的低地，并在区域边缘平滑过渡至全球遮罩。[区域高程图](https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/topography/gebco_08_rev_elev_C1_grey_geo.jpg) |

NASA 影像按其媒体使用指南使用。本作品向原作者与数据提供团队致谢。[NASA 媒体使用指南](https://www.nasa.gov/nasa-brand-center/images-and-media/)
