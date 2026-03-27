from flask import Flask, request, jsonify, render_template, send_from_directory
import mysql.connector
import numpy as np
from PIL import Image
import io
import os
import hashlib
from datetime import datetime

app = Flask(__name__)

# 数据库配置
DB_CONFIG = {
    'host': 'gw0.apac.seekdb.ai',
    'port': 2881,
    'user': 'u_dQyoYJAydrP5',
    'password': '148856246ea49ec6db4c02187c0c17a1',
    'database': 'd0_dQyoYJAydrP5',
    'ssl_disabled': False
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def init_db():
    """初始化数据库表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 创建宠物表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pets (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        category VARCHAR(50) NOT NULL,
        image_path VARCHAR(255) NOT NULL,
        image_hash VARCHAR(64) UNIQUE,
        embedding VECTOR(512),
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    cursor.close()
    conn.close()
    print("数据库初始化完成")

def get_image_embedding(image_path):
    """生成图片的向量嵌入 (使用简单的特征提取)"""
    try:
        img = Image.open(image_path).convert('RGB')
        img = img.resize((224, 224))
        
        # 简单的颜色直方图特征 + 位置特征
        img_array = np.array(img)
        
        # 颜色直方图 (每通道32个bin)
        features = []
        for i in range(3):
            hist, _ = np.histogram(img_array[:,:,i].flatten(), bins=32, range=(0, 256))
            features.extend(hist / hist.sum())
        
        # 添加一些简单的统计特征
        features.extend([
            img_array[:,:,0].mean() / 255.0,
            img_array[:,:,1].mean() / 255.0,
            img_array[:,:,2].mean() / 255.0,
            img_array[:,:,0].std() / 255.0,
            img_array[:,:,1].std() / 255.0,
            img_array[:,:,2].std() / 255.0,
        ])
        
        # 扩展到512维
        while len(features) < 512:
            features.extend(features[:512-len(features)])
        
        return features[:512]
    except Exception as e:
        print(f"处理图片 {image_path} 时出错: {e}")
        return None

def load_images_to_db():
    """将图片加载到数据库"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    categories = {
        'dog': '狗狗',
        'cat': '猫咪',
        'fish': '金鱼',
        'bird': '鸟儿'
    }
    
    base_path = '/root/.openclaw/workspace/petstore-app/images'
    
    for category, name in categories.items():
        category_path = os.path.join(base_path, category)
        if not os.path.exists(category_path):
            continue
            
        for i, filename in enumerate(os.listdir(category_path)):
            if not filename.endswith(('.jpg', '.jpeg', '.png')):
                continue
                
            image_path = os.path.join(category_path, filename)
            
            # 检查是否已存在
            with open(image_path, 'rb') as f:
                image_hash = hashlib.sha256(f.read()).hexdigest()
            
            cursor.execute("SELECT id FROM pets WHERE image_hash = %s", (image_hash,))
            if cursor.fetchone():
                print(f"图片 {filename} 已存在，跳过")
                continue
            
            # 检查路径是否已存在
            cursor.execute("SELECT id FROM pets WHERE image_path = %s", (image_path,))
            if cursor.fetchone():
                print(f"路径 {filename} 已存在，跳过")
                continue
            
            # 生成向量
            embedding = get_image_embedding(image_path)
            if embedding is None:
                continue
            
            # 转换为字符串格式
            embedding_str = '[' + ','.join(map(str, embedding)) + ']'
            
            # 插入数据库
            pet_name = f"{name}_{i+1}"
            cursor.execute("""
                INSERT INTO pets (name, category, image_path, image_hash, embedding, description)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (pet_name, category, image_path, image_hash, embedding_str, f"可爱的{pet_name}"))
            
            print(f"已加载: {pet_name}")
    
    conn.commit()
    cursor.close()
    conn.close()
    print("图片加载完成")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/pets')
def get_pets():
    """获取所有宠物列表"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    category = request.args.get('category')
    
    if category:
        cursor.execute("SELECT id, name, category, description FROM pets WHERE category = %s", (category,))
    else:
        cursor.execute("SELECT id, name, category, description FROM pets")
    
    pets = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(pets)

@app.route('/api/pets/<int:pet_id>/image')
def get_pet_image(pet_id):
    """获取宠物图片"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT image_path FROM pets WHERE id = %s", (pet_id,))
    result = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if result:
        image_path = result[0]
        directory = os.path.dirname(image_path)
        filename = os.path.basename(image_path)
        return send_from_directory(directory, filename)
    
    return jsonify({'error': '图片未找到'}), 404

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
    if query_embedding is None:
        return jsonify({'error': '无法处理图片'}), 400
    
    query_embedding_str = '[' + ','.join(map(str, query_embedding)) + ']'
    
    # 向量搜索
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT id, name, category, description,
                   cosine_distance(embedding, %s) as distance
            FROM pets
            ORDER BY distance ASC
            LIMIT 10
        """, (query_embedding_str,))
        
        results = cursor.fetchall()
    except Exception as e:
        print(f"搜索出错: {e}")
        # 如果向量搜索失败，返回随机结果
        cursor.execute("SELECT id, name, category, description, 0 as distance FROM pets LIMIT 10")
        results = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    # 清理临时文件
    if os.path.exists(upload_path):
        os.remove(upload_path)
    
    return jsonify(results)

@app.route('/api/stats')
def get_stats():
    """获取统计信息"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT category, COUNT(*) as count 
        FROM pets 
        GROUP BY category
    """)
    
    stats = cursor.fetchall()
    
    cursor.execute("SELECT COUNT(*) as total FROM pets")
    total = cursor.fetchone()['total']
    
    cursor.close()
    conn.close()
    
    return jsonify({
        'total': total,
        'categories': stats
    })

if __name__ == '__main__':
    init_db()
    load_images_to_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
