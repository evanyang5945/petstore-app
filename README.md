# 🐾 PetStore 智能宠物商店

基于 seekdb 向量数据库的以图搜图宠物商店应用。

## 功能特性

- ✅ **四种宠物类别**: 狗狗 🐕、猫咪 🐱、金鱼 🐠、鸟儿 🦜
- ✅ **向量数据库存储**: 使用 seekdb 存储图片向量
- ✅ **以图搜图**: 上传图片搜索相似宠物
- ✅ **Web 界面**: 美观的响应式前端界面
- ✅ **分类浏览**: 按类别浏览宠物画廊

## 技术栈

- **后端**: Flask + Python 3
- **数据库**: seekdb (MySQL + Vector)
- **前端**: HTML5 + CSS3 + JavaScript
- **向量计算**: NumPy + Pillow

## 快速开始

### 1. 确保应用正在运行

```bash
# 检查应用状态
curl http://localhost:5000/api/stats

# 如果未运行，启动应用
cd /root/.openclaw/workspace/petstore-app
python3 app_simple.py
```

### 2. 访问 Web 界面

打开浏览器访问: http://localhost:5000

### 3. 使用以图搜图功能

1. 在首页点击上传区域
2. 选择一张宠物图片
3. 系统会自动搜索相似的宠物

## API 接口

### 获取统计信息
```bash
GET /api/stats
```

### 获取宠物列表
```bash
GET /api/pets
GET /api/pets?category=dog  # 按类别筛选
```

### 获取宠物图片
```bash
GET /api/pets/{id}/image
```

### 以图搜图
```bash
POST /api/search
Content-Type: multipart/form-data

image: [图片文件]
```

## 数据库信息

- **实例 ID**: dQyoYJAydrP5
- **主机**: gw0.apac.seekdb.ai:2881
- **数据库**: d0_dQyoYJAydrP5
- **过期时间**: 2026-04-03

## 项目结构

```
petstore-app/
├── app.py              # 主应用 (完整版)
├── app_simple.py       # 简化版应用
├── requirements.txt    # Python 依赖
├── start.sh           # 启动脚本
├── run.sh             # 运行脚本
├── images/            # 宠物图片
│   ├── dog/          # 20 张狗狗图片
│   ├── cat/          # 20 张猫咪图片
│   ├── fish/         # 金鱼图片
│   └── bird/         # 鸟儿图片
└── templates/         # HTML 模板
    └── index.html    # 主页面
```

## 当前数据状态

- 狗狗: 20 只
- 猫咪: 20 只
- 金鱼: 18 只
- 总计: 58 只

## 注意事项

1. seekdb D0 实例有 7 天有效期，过期后数据会被清除
2. 以图搜图使用颜色直方图特征，适合颜色相似的图片搜索
3. 生产环境建议使用更强大的图像嵌入模型（如 CLIP）

## 后续优化方向

1. 使用深度学习模型生成更好的图像嵌入
2. 添加更多宠物类别
3. 实现用户收藏功能
4. 添加宠物详细信息页面
