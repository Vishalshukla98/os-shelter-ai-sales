from ..models import Qualification

def score(q: Qualification) -> int:
    weights={
        'buying_intent':.30,'evidence_strength':.20,'problem_intent':.15,
        'product_relevance':.15,'recency':.10,'location_relevance':.05,
        'buyer_fit':.03,'contactability':.02}
    return max(0,min(100,round(sum(getattr(q,k,0)*v for k,v in weights.items()))))
