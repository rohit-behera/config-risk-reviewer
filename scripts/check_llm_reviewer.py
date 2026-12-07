from risk_reviewer.schemas import ConfigDiff
from risk_reviewer.llm_reviewer import review_with_llm

config_diff = ConfigDiff(
    device="Router-01",
    diff="""
+line vty 0 4
+ transport input telnet
"""
)

response = review_with_llm(config_diff)

print(type(response))
print(response.model_dump())
print(response.risk)
print(response.action)