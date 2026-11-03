import os
from pathlib import Path
# 导入 Path 类，用来做面向对象的路径操作
from flask import Flask
from flask import send_from_directory
from flask import request	#Flask内部的请求库
# 导入 Flask

app = Flask(__name__)
# 新建 Flask

UPLOAD = Path("uploads")
# print(UPLOAD) 
# 调试代码，打印路径位置

os.makedirs("uploads", exist_ok=True)
# OS库写，mkdir文件夹，(exist_ok=True) 如果文件夹已经存在，不报错

@app.route("/", methods=["GET", "POST"])
# 用两种请求方式请求 Flask 后端
def index():
	if request.method == "POST":
		# 判断这次请求是不是 POST，如果是 POST就处理上传，如果是 GET就走下面的
		f = request.files.get("f") # 从 POST 请求里取上传的文件
		if f:
			f.save(os.path.join("uploads", f.filename))
			# OS库保存文件

	# 文件列表里加删除按钮（下载 + 删除），用纯文字链接避免 POST 问题
	files = "".join(
		f'<li>{name} &nbsp; <a href="/d?n={name}">下载</a> &nbsp; <a href="/del?n={name}">删除</a></li>'
		# 加一个"?"质询符号，以后小黄云做缓存的时候直接选忽略质询缓存
		for name in sorted(f for f in os.listdir("uploads") if os.path.isfile(os.path.join("uploads", f)))
	)

	return f"""
	<!DOCTYPE html>
	<html>
	<body>
		<h2>上传</h2>
		<form method="post" enctype="multipart/form-data">
			<input type="file" name="f">
			<button>上传</button>
		</form>
		<h2>文件列表</h2>
		<ul>{files or "<li>暂无文件</li>"}</ul>
	</body>
	</html>
	"""

@app.route("/del", methods=["GET", "POST"])
def delete():
	filename = request.args["n"]								# 取要删的文件名
	if ".." in filename or "/" in filename:
		return "非法文件名", 400									# 防路径穿越
	filepath = os.path.join("uploads", filename)				# 拼完整路径
	if os.path.isfile(filepath):
		os.remove(filepath)										# 删文件
	return index()												# 删完回到首页（这里有一个URL没处理，以后搞吧）

@app.route("/d")
def download():
	return send_from_directory(UPLOAD, request.args["n"], as_attachment=True)	# 发文件给浏览器下载
# app.run(port=8000)	# 在生产环境里请注释掉这一行让Waitress接管
app.run(port=8000,debug=True)	# 调试模式，在生产环境里请注释掉这一行让Waitress接管

# 在8000端口运行