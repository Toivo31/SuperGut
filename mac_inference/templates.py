"""Exact defined-relationship question used by the incoming ANLI LoRA run."""
from ._anli_template import DEFINITIONS, CHOICES


def relationship_question(hypothesis):
    return ('What is the relationship of the hypothesis to the premise?\nHypothesis: '+hypothesis+
            '\n\nRelationship definitions:\n'+'\n'.join(DEFINITIONS)+'\n\nChoose the relationship that holds.')
