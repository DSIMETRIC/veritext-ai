"""Trainable local binary baseline. No pre-trained weights or claimed accuracy."""
import asyncio
import math
import re
from collections import Counter

class NaiveBayesClassifier:
    def __init__(self, documents):
        self.counts = {0:Counter(),1:Counter()}
        self.docs = Counter()
        for text,label in documents:
            if type(label) is not int or label not in (0,1):
                raise ValueError('Expected labels 0 (human), 1 (AI)')
            self.docs[label] += 1
            self.counts[label].update(self.tokens(text))
        if not all(self.docs[c] for c in (0,1)):
            raise ValueError('Both classes required')
        self.vocab = set(self.counts[0]) | set(self.counts[1])
        if not self.vocab:
            raise ValueError('Empty training vocabulary')
        self.totals = {c:sum(self.counts[c].values()) for c in (0,1)}

    @staticmethod
    def tokens(text):
        return re.findall(r'\b\w+\b',text.casefold())

    def score(self,text):
        words = [w for w in self.tokens(text) if w in self.vocab]
        if not words:
            return {'model':'multinomial-nb','score':None,'matched_tokens':0,'calibrated':False}
        logs = []
        for c in (0,1):
            denom = self.totals[c]+len(self.vocab)
            logs.append(math.log(self.docs[c]/sum(self.docs.values()))+
                        sum(math.log((self.counts[c][w]+1)/denom) for w in words))
        m=max(logs)
        p=[math.exp(x-m) for x in logs]
        return {'model':'multinomial-nb','score':p[1]/sum(p),
                'matched_tokens':len(words),'calibrated':False}

    async def predict(self,text):
        return await asyncio.to_thread(self.score,text)
