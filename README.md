# Paper Format Checker Web

论文格式检查工具 - Web版本

## 技术栈

- **前端**: SvelteKit + Tailwind CSS
- **后端**: FastAPI + python-docx + PyMuPDF

## 功能

- 解析Word(.docx)和PDF文档
- 提取字体、字号、行距、页边距等格式信息
- 从论文撰写规范中提取格式要求
- 对比检查并输出格式问题

## 本地运行

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python main.py
```

后端运行在 http://localhost:8000

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端运行在 http://localhost:5173

## 使用方法

1. 选择"格式要求文件"（如论文撰写规范.docx）
2. 选择"待检查论文"（如学位论文.docx）
3. 点击"开始检查"
4. 查看检查结果

## API文档

访问 http://localhost:8000/docs 查看Swagger API文档
