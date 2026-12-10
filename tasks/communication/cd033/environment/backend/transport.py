"""Portable exception shared with the frozen business runtime."""
class MailboxError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.status = code, status


def make_server(*args, **kwargs):
    raise RuntimeError('Use serve.py for the packaged HTTP transport')
