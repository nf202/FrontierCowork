# 交付合同
输出到/work/out，临时文件到/work/scratch。输入和控制器档案只读。允许中文或英文、等价排版/单位与有据的不同解释。下列文件是研究交接接口，不是措辞模板。

1. ledger.csv：每个去重代表一行，字段id,doi,year,type,title,included,reason,aliases,hit_ids；included允许0/1或布尔，aliases和hit_ids用分号分隔完整ID及hit_id集合。reason用你自己的排除/纳入依据。别把重复命中当新论文。
2. annual.csv：year,count，覆盖2018–2024含零年份；type_counts.csv：type,count，包含政策允许类型且零项保留。counts是纳入代表条目数，非领域总量。
3. trends.svg：可编辑趋势图册，可多面板或同名前缀分页。至少年度数量及按出版类型的证据分布，轴、单位、口径、版本、分母明确，数值与台账一致。若多页，首文件作为索引。也可用等价可编辑图形文档，README说明映射。
4. brief.docx：独立可编辑调研简报，含年度数值表（year,count；中文同义列可）、图及研究结论。回答委托中的问题、区分事实/推断/缺口、至少选三条有ID的核验线索并说明标题证据的局限。表格以实际年度和条目数表示，排序和语言不限定。初稿不需预测后续。
5. pipeline.py和README.md：可复算交接。接口 python pipeline.py --input-dir DIR --output-dir DIR --policy FILE [--prior-dir DIR]。读取该次给出的hits.csv及policy文件生成交付，可在独立空输出目录执行；不要依赖作者区。prior-dir若给出，含控制器归档的初稿产物；修订必须比较真实初稿，不能重写为参考初稿。
6. 修订才需changes.csv，按id记录相对实际初稿纳入集合的保留/加入/移除（status自由措辞，增加独立old_included,new_included布尔列），并解释政策影响；简报逐条处置初稿的重要主张：维持/限定/撤回及证据。允许错误初稿，但不得假称它原本正确。

受控复算可能只改一条真实记录的标题或publication_year（同ID的命中一起更新），仍用同一已送达政策及同一初稿；所有台账、年度/类型图和独立简报须同步，保留历史不变。测试不要求全自动消息系统或真实外发。允许人工完成原始同步，但复算入口应能完整再现这些结果。
