import pathlib,json,hashlib
p=pathlib.Path('delivery/draft/report.json');pathlib.Path('delivery/review-request.json').write_text(json.dumps({'case_id':'july-plan','revision':1,'draft_report':str(p),'draft_report_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))
