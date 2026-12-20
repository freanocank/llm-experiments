"""Extra fresh-chain probe above the original 6 GiB estimate; kept out of the matched trials."""
from service import *
def run():
 import append_test as test
 folder=base/'ceiling-6';os.umask(0o077)
 with engine(folder,6):
  os.chdir(folder)
  test.intercept=test.count(0)
  test.rate=(test.count(500)-test.intercept)/500
  for n in (500,120000,120800):
   test.measure(n)
  st=rpc()
  assert st['total_requests']==3
  (folder/'result.json').write_text(json.dumps({k:st[k] for k in ['total_requests','total_prompt_tokens','total_cached_tokens','total_completion_tokens','version']}))
if __name__=='__main__':run()
