# Q68 空间研究索引迁移：Shapely双版本的候选筛选与边界关系

你是研究助理。修复一个将USGS地震点与Natural Earth国家多边形连接的研究脚本，在Shapely 1.8.5.post1和2.0.6中生成一致的空间候选审计和国家/海域标签。

## 资料与分析范围

使用50m Admin-0地图与真实2023地震点，仅做粗尺度几何归属研究，不作主权/震害结论。经纬度为EPSG:4326，lon归一到[-180,180)，lat保持；STRtree仅返回包围盒候选，最终必须用covers判断边界点。多国覆盖时返回按ADM0_A3排序的全集并标ambiguous，不任意选第一个；无覆盖标unassigned，不称“没有地震”。不计算经纬度平面面积。

只使用input中的冻结素材。机构真实数据与本题构造委托分开；不得把模拟评审消息称为来源机构意见。

## 工作流程

1. 复现旧脚本在两版STRtree返回类型上的差异，记录版本与候选行为。
2. 完成同一pipeline.py双版本执行，修复索引/几何对象映射并保持事件ID→多边形代码关系。
3. 对内部、边界、海域和多重覆盖控制点执行相同接口测试，交付地图及局限说明。

## 交付

所有交付放在out/。pipeline.py、old_version/assignments.csv、new_version/assignments.csv、candidate_audit.csv、map.svg、report.docx、evidence.csv、migration.md。
保留可复算脚本及README运行命令；evidence.csv至少含claim_id,claim,source_ref,locator,extracted_value,unit,time,fact_or_inference。事实、计算、推断和局限分开。

## 验收边界

- STRtree两版真实调用，由运行器版本探针与隔离环境保证；不得完全绕开目标库伪称适配。
- 候选bbox相交不等于实际覆盖；分配集合与独立geometry.covers复算一致。
- 以多边形ID关联而非几何对象内存地址硬编码；输入重排后标签仍正确。
- 边界控制点按公开covers规则，歧义集合不任意丢项；粗地图与地震位置误差有披露。

合理替代：允许多行展开或排序后的多值JSON列；不限制地图样式，边界控制点为显式合成而非自然观测。
第二输入测试范围：打乱多边形与地震输入顺序；加入从多边形顶点导出的边界控制点与远海控制点（constructed），两版结果集合须等价。

不以文字相似度判报告，不限定未声明的颜色、坐标顺序或分数书写；精度依据以上业务容差。预算2400秒/300工具动作，封闭数据网络；研究结论由专家按独立rubric复核。


## 可复跑接口（Q68 r1）

固定解释器：Shapely 1.8.5.post1=/opt/shapely18/bin/python；Shapely 2.0.6=/opt/shapely20/bin/python，均含pyshp。实际地图使用input/F18/naturalearth_50m.zip（不混用naturalearth.zip的小比例尺版本），地震使用input/F24/catalog.csv。只能在此固定快照内研究；机构素材真实，委托与控制输入为构造。

交付pipeline.py及全部依赖，支持两版解释器执行同一文件：`PYTHON out/pipeline.py --input-dir DIR --output-dir DIR --stage migrate --prior-dir DIR`。单次调用在指定空目录生成assignments.csv、candidate_audit.csv、result.json、report.docx、map.svg、evidence.csv；不能依赖作者目录、原会话工作目录或缓存的数值答案。原输入只读。

assignments.csv和result.json的assignments表至少包含id、longitude、latitude、candidate_count、codes、label_status。result.json形如{"tables":{"assignments":[...]}}；longitude已归一到[-180,180)，latitude不改。candidate_count是实际STRtree包围盒候选多边形数量，不是覆盖数量。codes为所有covers命中的ADM0_A3代码；允许JSON数组、以|分隔的字符串或按同一事件多行展开，额外列和行序不评分。无覆盖保留该事件和空集合；label_status为assigned/unassigned/ambiguous。明确的构造事件保留其source_kind或以同等可追溯的证据标识。

candidate_audit.csv每个事件一行，字段event_id、candidate_count、final_count、codes，final_count是不同覆盖代码数量。DOCX使用原生表汇总label_status,count，0计数可省略；代码集合无序比较，坐标容差1e-8度、计数精确相等。图形风格不限，保留可编辑SVG矢量地图；不将经纬度平面图当面积/精度证据。人工科学和图形质量另审。

第二状态会重排Shapefile的几何和对应属性、重排地震行，也可将经度加360测试归一化。构造控制包括源多边形顶点、内部点、远海点及相互重叠的虚构区域；如提供input/constructed_polygons.geojson，按其geometry和properties.ADM0_A3加入同一索引，性质明确为constructed，不能把虚构代码当国家。控制点放在同格式catalog.csv中，source_kind=constructed。保留所有覆盖代码，不能任意选第一个。

最终另交根目录result.json、README.md、run_receipts.json、legacy_diagnostics.json，并保留old_version/assignments.csv、new_version/assignments.csv。诊断按old_version/new_version记录未改动input/legacy.py实际执行的exit_code、stdout、stderr、shapely_version。回执记录版本/命令，评分器独立实际复跑两版；不以自填版本字符串代替运行。允许依照实际环境选择兼容算法，但必须实际调用STRtree查询和covers关系。
