from flask import Flask, request, jsonify, render_template, send_from_directory
import os
import numpy as np
from PIL import Image
import hashlib
import json

app = Flask(__name__)

# 数据存储 - 使用内存存储 + 文件持久化
DATA_FILE = '/tmp/petstore_data.json'
IMAGES_DIR = '/tmp/petstore_images'

# 确保目录存在
os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(os.path.join(IMAGES_DIR, 'dog'), exist_ok=True)
os.makedirs(os.path.join(IMAGES_DIR, 'cat'), exist_ok=True)
os.makedirs(os.path.join(IMAGES_DIR, 'fish'), exist_ok=True)
os.makedirs(os.path.join(IMAGES_DIR, 'bird'), exist_ok=True)

# 全局数据存储
pets_db = []
next_id = 1

def load_data():
    """从文件加载数据"""
    global pets_db, next_id
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
                pets_db = data.get('pets', [])
                next_id = data.get('next_id', 1)
                print(f"✅ 已加载 {len(pets_db)} 条记录")
        except Exception as e:
            print(f"⚠️ 加载数据失败: {e}")
            pets_db = []
            next_id = 1

def save_data():
    """保存数据到文件"""
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump({'pets': pets_db, 'next_id': next_id}, f)
    except Exception as e:
        print(f"⚠️ 保存数据失败: {e}")

def get_image_embedding(image_path):
    """生成图片的向量嵌入"""
    try:
        img = Image.open(image_path).convert('RGB')
        img = img.resize((224, 224))
        img_array = np.array(img)
        
        features = []
        for i in range(3):
            hist, _ = np.histogram(img_array[:,:,i].flatten(), bins=32, range=(0, 256))
            features.extend(hist / hist.sum() if hist.sum() > 0 else hist)
        
        features.extend([
            img_array[:,:,0].mean() / 255.0,
            img_array[:,:,1].mean() / 255.0,
            img_array[:,:,2].mean() / 255.0,
            img_array[:,:,0].std() / 255.0,
            img_array[:,:,1].std() / 255.0,
            img_array[:,:,2].std() / 255.0,
        ])
        
        while len(features) < 512:
            features.extend(features[:512-len(features)])
        
        return features[:512]
    except Exception as e:
        print(f"处理图片出错: {e}")
        return None

def cosine_similarity(vec1, vec2):
    """计算余弦相似度"""
    vec1 = np.array(vec1)
    vec2 = np.array(vec2)
    dot = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0
    return dot / (norm1 * norm2)

def init_sample_data():
    """初始化示例数据"""
    global next_id
    
    # 检查是否已有数据
    if pets_db:
        print(f"✅ 已有 {len(pets_db)} 条数据，跳过初始化")
        return
    
    print("🔄 初始化示例数据...")
    
    categories = {
        'dog': ('狗狗', 'https://images.unsplash.com/photo-1587300003388-59208cc962cb?w=400'),
        'cat': ('猫咪', 'https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?w=400'),
        'fish': ('金鱼', 'https://images.unsplash.com/photo-1522069169874-c58ec4b76be5?w=400'),
        'bird': ('鸟儿', 'https://images.unsplash.com/photo-1552728089-57bdde30beb3?w=400')
    }
    
    for cat_key, (cat_name, sample_image) in categories.items():
        for i in range(20):
            pet = {
                'id': next_id,
                'name': f'{cat_name}_{i+1}',
                'category': cat_key,
                'description': f'可爱的{cat_name}',
                'image_url': sample_image,
                'embedding': None  # 将在后续计算
            }
            pets_db.append(pet)
            next_id += 1
    
    save_data()
    print(f"✅ 已初始化 {len(pets_db)} 条数据")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/pets')
def get_pets():
    """获取宠物列表"""
    try:
        category = request.args.get('category')
        
        if category and category != 'all':
            pets = [p for p in pets_db if p['category'] == category]
        else:
            pets = pets_db
        
        # 移除 embedding 字段（太大）
        result = [{'id': p['id'], 'name': p['name'], 'category': p['category'], 
                   'description': p['description'], 'image_url': p.get('image_url', '')} 
                  for p in pets]
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/pets/<int:pet_id>/image')
def get_pet_image(pet_id):
    """获取宠物图片 - 使用外部图片URL"""
    try:
        pet = next((p for p in pets_db if p['id'] == pet_id), None)
        if pet and pet.get('image_url'):
            return jsonify({'image_url': pet['image_url']})
        return jsonify({'error': '图片未找到'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['POST'])
def search_pets():
    """以图搜图"""
    if 'image' not in request.files:
        return jsonify({'error': '请上传图片'}), 400
    
    file = request.files['image']
    
    # 保存上传的图片
    upload_path = '/tmp/upload_search.jpg'
    file.save(upload_path)
    
    # 生成查询向量
    query_embedding = get_image_embedding(upload_path)
    
    # 清理临时文件
    if os.path.exists(upload_path):
        os.remove(upload_path)
    
    if query_embedding is None:
        return jsonify({'error': '无法处理图片'}), 400
    
    try:
        # 计算相似度
        results = []
        for pet in pets_db:
            if pet.get('embedding'):
                similarity = cosine_similarity(query_embedding, pet['embedding'])
                distance = 1 - similarity
                
                results.append({
                    'id': pet['id'],
                    'name': pet['name'],
                    'category': pet['category'],
                    'description': pet['description'],
                    'image_url': pet.get('image_url', ''),
                    'distance': distance
                })
        
        # 按距离排序
        results.sort(key=lambda x: x['distance'])
        
        return jsonify(results[:10])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def get_stats():
    """获取统计信息"""
    try:
        stats = {}
        for pet in pets_db:
            cat = pet['category']
            stats[cat] = stats.get(cat, 0) + 1
        
        categories = [{'category': k, 'count': v} for k, v in stats.items()]
        
        return jsonify({
            'total': len(pets_db),
            'categories': categories
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health')
def health():
    """健康检查"""
    return jsonify({'status': 'ok', 'pets_count': len(pets_db)})

# 启动时加载数据
load_data()
init_sample_data()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
