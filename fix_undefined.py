import re
p = 'docs/screenshots/index.html'
data = open(p, encoding='utf-8', errors='replace').read()
idx = data.find('undefined')
print('index:', idx)
if idx >= 0:
    print(repr(data[idx-300:idx+300]))
