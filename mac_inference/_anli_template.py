"""Immutable ANLI training vocabulary; copied from anli_lora.protocol."""
DEFINITIONS = ['Entailment: if the premise is true, the hypothesis must also be true.', 'Neutral: the premise does not determine whether the hypothesis is true or false.', 'Contradiction: if the premise is true, the hypothesis must be false.']
CHOICES = ['Entailment: the premise supports the hypothesis.', 'Neutral: the premise neither establishes nor rules out the hypothesis.', 'Contradiction: the premise rules out the hypothesis.']
