# 吞食帝国城市夜光署名

大环城市灯光的观测素材取自 NASA Earth Observatory 的 2016 年 Black Marble 全球灰度夜光图。输入为 13,500 × 6,750 像素的 3 公里级产品，由 Suomi NPP 卫星的 VIIRS 仪器观测合成。按发布者要求，原始影像署名为 **NASA's Goddard Space Flight Center**。科学负责人 Miguel Román（NASA/GSFC），图像处理 Joshua Stevens（SSAI）。[2016 年全球灰度图与原图下载](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/) · [科学及图像团队](https://svs.gsfc.nasa.gov/30876/) · [NASA 媒体使用指南](https://www.nasa.gov/nasa-brand-center/images-and-media/)

本作用 32 处地球城镇与交通廊道的灯光形态，旋转、变形并叠合为 537 片聚落。十六组工业区域的分布、矿运干线与支线走向，以及六处既有城区和五座港口之间的联系，均为本作在环面上重新绘制。沿大环绕行一周时，连续灯带会分岔、穿越暗区，再汇入下一座城市；贴图以暖白和琥珀色区分灯源。

`textures/ironwork/Imperial_settlement_geography.png` 是 16,384 × 3,840 的 sRGB 夜光图。`source/atlas_city_generator.py` 采用固定随机种子，可通过 `--viirs` 指定上述原图重新生成。Blender 中可在节点组 `Empire / continental urban geography` 调整各区灯光的强度与日照响应。地球本身的观测影像另见[地球影像与数据署名](earth-credits.md)。
