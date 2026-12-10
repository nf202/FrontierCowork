"""Harbor 0.24 fixed network-none Docker adapter for this single-service task.

Docker Desktop lacks the eBPF support used by Harbor's dynamic egress sidecar.
This adapter supports only the fixed no-network contract, enforced by Compose
network_mode:none and verified on the actual created container. No host package
is patched and no network-enabled fallback is used. MIT.
"""
import json,subprocess
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.task.config import NetworkMode

class NetworklessDocker(DockerEnvironment):
    @staticmethod
    def _requires_egress_control(**kwargs): return False

    @property
    def capabilities(self):
        return super().capabilities.model_copy(update={'disable_internet':True,'stream':False})

    def validate_network_policy_support(self, network_policy=None):
        policy=network_policy or self.network_policy
        if policy.network_mode != NetworkMode.NO_NETWORK or policy.allowed_hosts:
            raise ValueError('Task41 adapter supports fixed no-network only')

    async def _apply_network_policy(self, network_policy):
        self.validate_network_policy_support(network_policy)

    async def start(self,force_build):
        source=(self.environment_dir/'docker-compose.yaml').read_text()
        if 'network_mode: none' not in source:
            raise ValueError('fixed network-none compose definition required')
        await super().start(force_build)
        found=await self._run_docker_compose_command(['ps','-q','main'])
        cid=found.stdout.strip()
        if not cid:raise RuntimeError('main container not found after startup')
        actual=json.loads(subprocess.run(['docker','inspect',cid],check=True,capture_output=True,text=True,timeout=30).stdout)[0]
        if actual['HostConfig']['NetworkMode']!='none' or actual['NetworkSettings']['Networks']:
            # Docker's none network may be explicitly listed but has no endpoint.
            networks=actual['NetworkSettings']['Networks']
            if actual['HostConfig']['NetworkMode']!='none' or set(networks)-{'none'}:
                raise RuntimeError('Docker did not enforce network_mode:none')
        self.logger.info('Task41 verified fixed network:none on container %s image %s',actual['Id'],actual['Image'])
