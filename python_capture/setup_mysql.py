"""
MySQL Database Setup Script
데이터베이스 초기화 및 연결 테스트
"""

import sys
import os
import pymysql
from pathlib import Path

def setup_database():
    """데이터베이스 설정 및 초기화"""
    
    # 데이터베이스 설정
    config = {
        'host': 'localhost',
        'port': 3300,
        'user': 'root',
        'password': '1234',
        'database': 'ai3d_vision'
    }
    
    try:
        # 데이터베이스 연결 (데이터베이스 생성 전)
        connection = pymysql.connect(
            host=config['host'],
            port=config['port'],
            user=config['user'],
            password=config['password']
        )
        
        print("✓ MySQL 연결 성공")
        
        with connection.cursor() as cursor:
            # 데이터베이스 생성
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {config['database']} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"✓ 데이터베이스 '{config['database']}' 확인/생성 완료")
            
            # 데이터베이스 선택
            cursor.execute(f"USE {config['database']}")
        
        connection.close()
        
        # 스키마 파일 읽기 및 실행
        schema_file = Path(__file__).parent.parent / "database" / "schema" / "database_schema.sql"
        
        if schema_file.exists():
            connection = pymysql.connect(
                host=config['host'],
                port=config['port'],
                user=config['user'],
                password=config['password'],
                database=config['database'],
                charset='utf8mb4'
            )
            
            with connection.cursor() as cursor:
                # SQL 파일 읽기
                with open(schema_file, 'r', encoding='utf-8') as f:
                    sql_content = f.read()
                
                # DELIMITER 제거 및 쿼리 분리
                # MySQL 스토어드 프로시저 처리를 위해 단순화
                queries = [q.strip() for q in sql_content.split(';') if q.strip() and not q.strip().startswith('--')]
                
                for query in queries:
                    if query and not query.startswith('DELIMITER'):
                        try:
                            cursor.execute(query)
                        except Exception as e:
                            # 일부 쿼리는 이미 실행되었을 수 있음
                            if "already exists" not in str(e).lower():
                                print(f"  경고: {str(e)[:50]}")
            
            connection.commit()
            connection.close()
            print("✓ 데이터베이스 스키마 초기화 완료")
        else:
            print(f"⚠ 스키마 파일을 찾을 수 없습니다: {schema_file}")
        
        # 최종 연결 테스트
        connection = pymysql.connect(
            host=config['host'],
            port=config['port'],
            user=config['user'],
            password=config['password'],
            database=config['database']
        )
        
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print(f"✓ 테이블 수: {len(tables)}")
            for table in tables:
                print(f"  - {table[0]}")
        
        connection.close()
        print("\n✓ 데이터베이스 설정 완료!")
        return True
        
    except Exception as e:
        print(f"❌ 데이터베이스 설정 실패: {e}")
        print("\n수동 설정 방법:")
        print(f"1. MySQL에 접속: mysql -h {config['host']} -P {config['port']} -u {config['user']} -p")
        print(f"2. 데이터베이스 생성: CREATE DATABASE {config['database']};")
        print(f"3. 스키마 실행: source {schema_file}")
        return False

if __name__ == "__main__":
    print("="*60)
    print("MySQL Database Setup")
    print("="*60)
    setup_database()
