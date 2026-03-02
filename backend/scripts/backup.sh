#!/bin/bash
# 数据库备份脚本

BACKUP_DIR="/backup/college_oa"
DATE=$(date +%Y%m%d_%H%M%S)
# 数据库配置 - 优先从环境变量读取
DB_NAME=${DB_NAME:-"college_oa"}
DB_USER=${DB_USER:-"root"}
DB_PASSWORD=${DB_PASSWORD:-""}

if [ -z "$DB_PASSWORD" ]; then
    echo "错误: 未设置 DB_PASSWORD 环境变量，请检查 .env 或系统配置"
    exit 1
fi

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份数据库 - 使用 --no-tablespaces 避免某些权限限制，增加错误捕获
echo "[$(date)] 开始备份数据库 $DB_NAME..."
if mysqldump -u$DB_USER -p$DB_PASSWORD $DB_NAME > $BACKUP_DIR/db_$DATE.sql 2>/tmp/backup_error.log; then
    # 压缩备份文件
    gzip $BACKUP_DIR/db_$DATE.sql
    
    # 删除7天前的备份
    find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete
    
    echo "[$(date)] 备份完成: $BACKUP_DIR/db_$DATE.sql.gz"
else
    echo "[$(date)] 备份失败！错误详情:"
    cat /tmp/backup_error.log
    exit 1
fi
