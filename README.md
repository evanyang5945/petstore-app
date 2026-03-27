# 🐾 PetStore 智能宠物商店

基于向量搜索的以图搜图宠物商店应用。

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/evanyang5945/petstore-app)

## 功能特性

- ✅ **四种宠物类别**: 狗狗 🐕、猫咪 🐱、金鱼 🐠、鸟儿 🦜
- ✅ **向量搜索**: 使用 NumPy 实现余弦相似度计算
- ✅ **以图搜图**: 上传图片搜索相似宠物
- ✅ **Web 界面**: 美观的响应式前端界面

## 技术栈

- **后端**: Flask + Gunicorn
- **向量计算**: NumPy + Pillow
- **前端**: HTML5 + CSS3 + JavaScript

## API 接口

### 获取统计信息
```bash
GET /api/stats
```

### 获取宠物列表
```bash
GET /api/pets
GET /api/pets?category=dog
```

### 以图搜图
```bash
POST /api/search
Content-Type: multipart/form-data

image: [图片文件]
```

### 健康检查
```bash
GET /api/health
```

## 部署

点击上方 "Deploy to Render" 按钮即可一键部署。

## 本地开发

```bash
pip install -r requirements.txt
python app_render.py
```

访问 http://localhost:5000
