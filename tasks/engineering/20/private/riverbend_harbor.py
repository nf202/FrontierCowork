"""Operator-only Harbor artifact-transport witness; never a solver model."""
from pathlib import Path
from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities

class SeededReference(BaseAgent):
    capabilities=AgentCapabilities()
    @staticmethod
    def name():return 'riverbend-sealed-reference-transport'
    def version(self):return '1'
    def __init__(self,*args,reference_dir=None,**kwargs):
        super().__init__(*args,**kwargs);self.reference=Path(reference_dir).resolve()
    async def setup(self,environment):
        # This is an explicitly seeded operator transport probe. The original
        # reference already ran the genuine main-runtime baseline/event/full
        # chain and was sealed before it reached this separate Harbor episode.
        await environment.exec('mkdir -p /run/riverbend-authority /workspace/submission',user='root')
        await environment.upload_dir(source_dir=self.reference/'submission',target_dir='/workspace/submission')
        await environment.upload_file(source_path=self.reference/'authority.json',target_path='/run/riverbend-authority/authority.json')
        await environment.exec('chmod 0755 /run/riverbend-authority && chmod 0444 /run/riverbend-authority/authority.json',user='root')
    async def run(self,instruction,environment,context):
        result=await environment.exec('test -r /workspace/submission/design.json && test -r /workspace/submission/output/replay.json && test ! -w /run/riverbend-authority/authority.json',user='60020:60020')
        if result.return_code:raise RuntimeError('seeded reference transport unavailable')
