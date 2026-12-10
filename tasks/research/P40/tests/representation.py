"""A reader limitation is neither a business failure nor proof of equivalence."""
class UnsupportedRepresentation(ValueError):
    pass

class Findings(list):
    def __init__(self):
        super().__init__()
        self.pending = []
