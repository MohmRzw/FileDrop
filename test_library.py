from pathlib import Path
import os,sys,tempfile,time
sys.path.insert(0,os.getcwd())
with tempfile.TemporaryDirectory() as tmp:
 os.environ['STORE']=tmp
 for role in ('admin','upload'):Path(tmp,role).write_text('disabled')
 import app as a
 a.app.testing=True
 c=a.app.test_client()
 with c.session_transaction() as s:s.update(admin=True,csrf='qa')
 n=0
 try:
  for count in [0,1,10,100,1000,10000]:
   a.db.execute('BEGIN')
   a.db.executemany('INSERT INTO files VALUES(?,?,?,?,?,?)',[(str(i),f'file-{i}.txt',i,2000000000+i,1,0) for i in range(n,count)])
   a.db.commit()
   t=time.perf_counter()
   r=c.get('/admin')
   assert r.status_code==200
   print(count,round(time.perf_counter()-t,4),len(r.data),r.data.count(b'class="item"'),flush=True)
   assert r.data.count(b'class="item"')==min(10,count) and len(r.data)<100000
   n=count
  assert a.app.test_client().get('/admin/library').status_code==403
  def page(**args):
   return c.get('/admin/library',query_string=args).json
  assert page(page=999)['count']==10000 and 'file-0.txt' in page(page=999)['html']
  assert 'file-9999.txt' in page(sort='size')['html']
  assert page(search='FILE-15.txt')['count']==1
  assert page(kind='3')['count']==10000 and page(kind='0')['count']==0
  assert page(filter='active')['count']==10000
  assert page(filter='paused')['count']==0
  assert c.get('/admin/library?page=bad').status_code==400
  print('PASS paging')
 finally:a.db.close()
