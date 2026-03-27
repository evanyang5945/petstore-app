from flask import Flask, request, jsonify, render_template, send_from_directory
import mysql.connector
import numpy as np
from PIL import Image
import os
import hashlib

app = Flask(__name__)

# 数据库配置
DB_CONFIG = {
    'host': 'gw0.apac.seekdb.ai',
    'port': 2881,
    'user': 'u_dQyoYJAydrP5',
    'password': '148856246ea49ec6db4c02187c0c17a1',
    'database': 'd0_dQyoYJAydrP5'
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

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

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/pets')
def get_pets():
    """获取宠物列表"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        category = request.args.get('category')
        
        if category and category != 'all':
            cursor.execute("SELECT id, name, category, description FROM pets WHERE category = %s", (category,))
        else:
            cursor.execute("SELECT id, name, category, description FROM pets")
        
        pets = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify(pets)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/pets/<int:pet_id>/image')
def get_pet_image(pet_id):
    """获取宠物图片"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT image_path FROM pets WHERE id = %s", (pet_id,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            image_path = result[0]
            if os.path.exists(image_path):
                directory = os.path.dirname(image_path)
                filename = os.path.basename(image_path)
                return send_from_directory(directory, filename)
        
        return jsonify({'error': '图片未找到'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['POST'])
def search_pets():
    """以图搜图 - 使用 Python 计算相似度"""
    if 'image' not in request.files:
        return jsonify({'error': '请上传图片'}), 400
    
    file = request.files['image']
    
    # 保存上传的图片
    upload_path = '/tmp/upload_search.jpg'
    file.save(upload_path)
    
    # 生成查询向量
    query_embedding = get_image_embedding(upload_path)
    if query_embedding is None:
        return jsonify({'error': '无法处理图片'}), 400
    
    try:
        # 从数据库获取所有宠物向量
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT id, name, category, description, embedding FROM pets")
        all_pets = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        # 计算相似度
        results = []
        for pet in all_pets:
            if pet['embedding']:
                # 解析向量字符串
                embedding_str = pet['embedding'].strip('[]')
                pet_vector = [float(x) for x in embedding_str.split(',')]
                
                similarity = cosine_similarity(query_embedding, pet_vector)
                distance = 1 - similarity
                
                results.append({
                    'id': pet['id'],
                    'name': pet['name'],
                    'category': pet['category'],
                    'description': pet['description'],
                    'distance': distance
                })
        
        # 按距离排序（距离越小越相似）
        results.sort(key=lambda x: x['distance'])
        
        # 清理临时文件
        if os.path.exists(upload_path):
            os.remove(upload_path)
        
        return jsonify(results[:10])
        
    except Exception as e:
        if os.path.exists(upload_path):
            os.remove(upload_path)
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def get_stats():
    """获取统计信息"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT category, COUNT(*) as count FROM pets GROUP BY category")
        stats = cursor.fetchall()
        
        cursor.execute("SELECT COUNT(*) as total FROM pets")
        total = cursor.fetchone()['total']
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'total': total,
            'categories': stats
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 50)
    print("🐾 PetStore 智能宠物商店")
    print("=" * 50)
    print("\n应用正在启动...")
    print("访问: http://localhost:5000")
    print("\n按 Ctrl+C 停止\n")
    app.run(host='0.0.0.0', port=5000, debug=False)
