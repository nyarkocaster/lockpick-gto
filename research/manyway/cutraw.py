import sys
s=open(sys.argv[1]).read(); s=s[:s.rindex('#END\n')+5]; open(sys.argv[2],'w').write(s); print(sys.argv[2], s.count('#END\n'))
