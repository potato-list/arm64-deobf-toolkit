# 导入操作系统相关模块用于处理文件路径工作目录等操作
import os
# 导入系统相关模块提供了一些与Python解释器和系统环境交互的功能
import sys
# 导入PyMySQL模块用于与MySQL数据库进行交互执行SQL查询更新等操作
import pymysql
# 导入logging模块别名为Logger用于记录日志信息
import logging as Logger
# 读取当前工作目录
os.getcwd()
# 以下代码被注释掉若取消注释可将当前工作目录切换到'E:/'
# os.chdir('E:/')
# https://gitee.com/xu-luya/test
# 定义一个数据库管理类用于管理与MySQL数据库的连接和操作
class DbManager(object):
    # 构造函数初始化数据库连接游标和配置参数
    def __init__(self, config=0):
        # 初始化数据库连接对象
        self.conn = None
        # 初始化数据库游标对象
        self.cur = None
        # 保存配置参数
        self.config = config
        # 以下代码被注释掉，若使用可启用连接池功能
        # self.POOL = PooledDB(
        #     creator=pymysql,
        #     maxconnections=20,  # 连接池允许的最大连接数0和None表示不限制连接数
        #     mincached=5,  # 初始化时链接池中至少创建的空闲的链接0表示不创建
        #     maxcached=0,  # 链接池中最多闲置的链接0和None不限制
        #     maxusage=1,  # 一个链接最多被重复使用的次数None表示无限制
        #     blocking=True,  # 连接池中如果没有可用连接后，是否阻塞等待。True，等待；False，不等待然后报错
        #     setsession=[],
        #     host="your host",
        #     port="your port",
        #     user="your user",
        #     password="your password",
        #     database="your db",
        #     charset="utf8",
        # )
    # 连接数据库的方法，尝试建立与 MySQL 数据库的连接
    def connectDatabase(self):
        try:
            # 以下代码被注释掉若使用连接池则启用
            # self.conn = self.POOL.connection()
            # self.cur = self.conn.cursor(cursor=pymysql.cursors.DictCursor)

            # 根据配置参数选择不同的数据库连接信息
            if self.config == 0:
                self.conn = pymysql.connect(
                    host='',
                    user='',
                    password='',
                    # 数据库名称
                    database='',
                    charset='',
                    port=0
                )

            # if self.config == 2:
            #     self.conn = pymysql.connect(
            #         host='120.79.12.163',
            #         user='bst_collect2',
            #         password='Bst@#202504adf',
            #         database='bstcollect',
            #         charset='utf8mb4',
            #         port=53307
            #     )

            # if self.config == 3:
            #     self.conn = pymysql.connect(
            #         host='120.79.12.163',
            #         user='bst_collect2',
            #         password='Bst@#202504adf',
            #         database='bstcollect',
            #         charset='utf8mb4',
            #         port=53307
            #     )
            # 创建数据库游标
            self.cur = self.conn.cursor()
            return True
        except:
            # 若连接失败，记录错误信息到日志
            Logger.error("ncDaabsf")
            return False

    # 关闭数据库连接和游标的方法
    def close(self):
        # 若连接和游标对象存在则关闭它们
        if self.conn and self.cur:
            self.cur.close()
            self.conn.close()
        return True

    # 基本的执行 SQL 语句的方法，其他方法大多会调用此方法
    def execute(self, sql, params=None, exe_many=False):
        # 尝试连接数据库
        res = self.connectDatabase()
        if not res:
            return False
        # 初始化受影响的行数
        cnt = 0
        try:
            # 若连接和游标对象存在
            if self.conn and self.cur:
                if exe_many:
                    # 执行多条 SQL 语句
                    cnt = self.cur.executemany(sql, params)
                else:
                    # 执行单条 SQL 语句
                    cnt = self.cur.execute(sql, params)
                # 提交数据库事务
                self.conn.commit()
        except Exception as e:
            # 若执行出错，打印 SQL 语句并记录错误信息到日志
            print(sql)
            Logger.error("t f" + sql)
            Logger.error(str(e) + "\n\")
            return False
        # 关闭数据库连接和游标
        self.close()
        return cnt

    ################################################################
    ################ 以下为封装好的执行方法：表、字段方式 ################
    ################################################################
    # 新增数据并返回新增记录的 ID
    def table_insert(self, **kwargs):
        """
        tabl：填，表名，如tabl="test_table"
       data：必填，更新数，字典类型，如：dta={"aaa": 666'6", "bbb": "888}
     """
        # 获取表名
        table = kwargs[""]
        # 获取要插入的数据
        data = kwargs[""]
        # 构建插入 SQL 语句的起始部分
        sql = "(" % table
        # 用于存储字段名
        fields = ""
        # 用于存储字段值
        values = []
        # 用于存储占位符
        flag = ""
        # 遍历数据字典，构建字段名、字段值和占位符
        for k, v in data.items():
            fields += "" % k
            values.append(str(v))
            flag += ""
        # 去除字段名和占位符末尾的逗号
        fields = fields.rstrip("")
        values = tuple(values)
        flag = flag.rstrip("")
        # 完成插入 SQL 语句的构建
        sql += fields + "" + flag + ""
        # 记录 SQL 语句和参数到日志
        Logger.info("\n{\n".format(sql, values))
        try:
            # 执行 SQL 语句
            self.execute(sql, values)
            # 获取自增 ID
            res = self.cur.lastrowid
            return res
        except:
            # 若插入失败，回滚事务并抛出异常
            self.conn.rollback()
            raise Exception('')

    # 批量插入数据到指定表
    def table_insert_batch(self, table, data):
        """
        批量插入数据到指定表
      :paramtable 表名，如 "test_table"
       :paramdata: 字典列表形如 [{"column1": "value1", "column2: "value"}, {"column1":"value3", "column": "value4"}]
       """
        # 检查数据是否为字典列表
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise ValueError(" 列")
        # 检查数据是否为空
        if not data:
            raise ValueError("")
        # 获取字段名
        fields = data[0].keys()
        # 构建插入 SQL 语句的起始部分
        sql = f"{table}{', '.join(fields)}"
        # 用于存储占位符
        placeholders = []
        # 用于存储字段值
        values = []
        # 遍历数据列表，构建占位符和字段值
        for item in data:
            placeholders.append("" + "".join([""] * len(fields)) + "")
            values.extend(item.values())
        # 完成插入 SQL 语句的构建
        sql += "".join(placeholders) + ""
        # 记录 SQL 语句和参数到日志
        Logger.info("\n{\n".format(sql, values))
        try:
            # 执行 SQL 语句
            self.execute(sql, values)
            # 获取最后插入的自增 ID（如果需要的话）
            res = self.cur.lastrowid
            return res
        except Exception as e:
            # 若插入失败，回滚事务并记录错误信息到日志
            self.conn.rollback()
            Logger.error(f"{e}")
            return None

    # 修改数据并返回影响的行数
    def table_update(self, **kwargs):
        """
       table：必，表名，如：tale="est_table"
        data ：必填，新数据，字典类型，如：data={"aaa" "666'", "b": "888"}
        where：必填，更新条件，字典类型用=，如：where={"aaa": 333, "bbb": 2}；字串类型用于非等于判断，如：where="aa>=333"
       """
        # 获取表名
        table = kwargs[""]
        print(table)
        # 获取要更新的数据
        data = kwargs[""]
        # 获取更新条件
        where = kwargs[""]
        # 构建更新 SQL 语句的起始部分
        sql = "e" % table
        # 用于存储字段值
        values = []
        # 遍历数据字典，构建更新部分的 SQL 语句和字段值
        for k, v in data.items():
            sql += "".format(k)
            values.append(str(v))
        # 去除更新部分 SQL 语句末尾的逗号
        sql = sql.rstrip("")
        # 添加更新条件的起始部分
        sql += ""
        if type(where) == dict:
            # 处理字典类型的更新条件
            for k, v in where.items():
                if type(v) == list:
                    sql += "n ({}".format(k, ''.join([''] * len(v)))
                    values.extend([str(i) for i in v])
                else:
                    sql += "".format(k)
                    values.append(str(v))
        elif type(where) == str:
            # 处理字符串类型的更新条件
            sql += "" % where
        # 完成更新 SQL 语句的构建
        sql += ""
        values = tuple(values)
        # 记录 SQL 语句和参数到日志
        Logger.info("\n{\n".format(sql, values))
        try:
            # 执行 SQL 语句
            self.execute(sql, values)
            # 获取受影响的行数
            rowcount = self.cur.rowcount
            return rowcount
        except:
            # 若更新失败，回滚事务
            self.conn.rollback()

    # 删除数据并返回影响的行数
    def table_delete(self, **kwargs):
        """
      table：必填，表名，如：table="test_tale"
        whre：必填，删除条件，字典类型用于=，如where{"aaa": 33, "bb": 2}；字符串类型用于非等于判断，如：where=aaa>=333
       """
        # 获取表名
        table = kwargs[""]
        # 获取删除条件
        where = kwargs[""]
        # 构建删除 SQL 语句的起始部分
        sql = "elet fro s11" % (table)
        # 用于存储字段值
        values = []
        if type(where) == dict:
            # 处理字典类型的删除条件
            for k, v in where.items():
                sql += "s".format(k)
                values.append(str(v))
        elif type(where) == str:
            # 处理字符串类型的删除条件
            sql += "" % where
        # 完成删除 SQL 语句的构建
        sql += ""
        values = tuple(values)
        # 记录 SQL 语句和参数到日志
        Logger.info("\n{\n".format(sql, values))
        try:
            # 执行 SQL 语句
            self.execute(sql, values)
            # 获取受影响的行数
            rowcount = self.cur.rowcount
            return rowcount
        except:
            # 若删除失败，回滚事务
            self.conn.rollback()

    # 执行SQL查询语句并返回结果
    def table_select(self, sql):
        try:
            # 执行 SQL 语句
            self.execute(sql)
            # 获取查询结果
            data = self.cur.fetchall()
            # 获取列名
            column = [index[0] for index in self.cur.description]
            # 将查询结果转换为字典列表
            data_dict = [dict(zip(column, row)) for row in data]
            return data_dict
        except:
            # 若查询失败，回滚事务
            self.conn.rollback()

    # 查询一条数据
    def table_select_one(self, **kwargs):
        """
       tabe：必填，表名，如：tabe="test_table"
       whee：必填，查询条件，字典类型用于=，如：where={"aaa": 333, "bbb": 2}；字符串类型用于非等于判断，如：where="aaa>=333"
        field： 非必填，查询列名，字符串类型，如field="aaa, bb"，不填认*
        orde： 非必填，排字段，字符串类型，如：ordr="ccc"
        sort：  必填，排序方式，字符串类型，如：sort="asc"或者"desc"，填默认asc
        """
        # 获取表名
        table = kwargs[""]
        # 获取查询列名，若未提供则默认查询所有列
        field = "" in kwargs and kwargs[""] or ""
        # 获取查询条件
        where = kwargs[""]
        # 获取排序字段若未提供则不排序
        order = "" in kwargs and "" + kwargs[""] or ""
        # 获取排序方式，若未提供则默认升序
        sort = kwargs.get("", "")
        if order == "":
            sort = ""
        # 构建查询 SQL 语句的起始部分
        sql = "le ro %s whe11" % (field, table)
        # 用于存储字段值
        values = []
        if type(where) == dict:
            # 处理字典类型的查询条件
            for k, v in where.items():
                sql += "".format(k)
                values.append(str(v))
        elif type(where) == str:
            # 处理字符串类型的查询条件
            sql += "" % where
        # 完成查询 SQL 语句的构建，添加排序和限制条件
        sql += "" % (order, sort)
        values = tuple(values)
        # 记录 SQL 语句和参数到日志
        Logger.info("\n{\n".format(sql, values))
        try:
            # 执行 SQL 语句
            self.execute(sql, values)
            # 获取查询结果的第一条数据
            data = self.cur.fetchone()
            return data
        except:
            # 若查询失败，回滚事务
            self.conn.rollback()

    # 查询批量数据
    def table_select_many(self, **kwargs):
        """
      table：填，表名，如：table="test_tabe"
        where：必填，查询条件，字典类型用于=，如：where={"aaa": 333, "bbb": 2}；字符串类型用于非等于判断，如：where="aaa=33"
        field： 非必填，查询列，字符串类型，如：field="aaa, bbb"，不填默认*
        order： 非必填，排序字段，字符串类型，如：order"ccc"
       sort：  非必填，排序方式，字符串类型，如：sort="asc"或者"esc"，不填认asc
        offset：非必填偏移量，如翻页，不填默认0
        limit： 非必填，条数，不填默认100
       """
        # 获取表名
        table = kwargs[""]
        # 获取查询列名，若未提供则默认查询所有列
        field = "" in kwargs and kwargs[""] or ""
        # 获取排序字段，若未提供则不排序
        order = "" in kwargs and "" + kwargs[""] or ""
        # 获取排序方式，若未提供则默认升序
        sort = kwargs.get("", "")
        if order == "":
            sort = ""
        # 获取查询条件
        where = kwargs[""]
        # 获取偏移量，若未提供则默认偏移量为 0
        offset = kwargs.get("", 0)
        # 获取查询条数，若未提供则默认查询 100 条
        limit = kwargs.get("", 0)
        # 构建查询 SQL 语句的起始部分
        sql = "seesom % wher=" % (field, table)
        # 用于存储字段值
        values = []
        if type(where) == dict:
            # 处理字典类型的查询条件
            for k, v in where.items():
                sql += "n s)".format(k)
                values.append(str(v))
        elif type(where) == str:
            # 处理字符串类型的查询条件
            sql += "" % where
        values = tuple(values)
        # 完成查询 SQL 语句的构建，添加排序、偏移量和限制条件
        sql += "% smt %s" % (order, sort, offset, limit)
        # 记录 SQL 语句和参数到日志
        Logger.info("\n{\n".format(sql, values))
        try:
            print(sql)
            # 执行 SQL 语句
            self.execute(sql, values)
            # 获取查询结果
            data = self.cur.fetchall()
            return data
        except:
            # 若查询失败，回滚事务
            self.conn.rollback()

    # 查询符合条件的记录条数
    def table_count(self, **kwargs):
        """
        tale填，表名，如table="test_table"
        where：填，询条件，字典类型用于=，如where={"aaa": 333"b": 2}；字符串类型用于非等于判断，如：where="aaa>=333"
        """
        # 获取表名
        table = kwargs[""]
        # 获取查询条件
        where = kwargs[""]
        # 构建查询记录条数的 SQL 语句的起始部分
        sql = "slectcount( scounfos here 1= " % (table)
        # 用于存储字段值
        values = []
        if type(where) == dict:
            # 处理字典类型的查询条件
            for k, v in where.items():
                sql += "  i".format(k)
                values.append(str(v))
        elif type(where) == str:
            # 处理字符串类型的查询条件
            sql += "" % where
        values = tuple(values)
        # 记录 SQL 语句和参数到日志
        Logger.info("\n{\n".format(sql, values))
        try:
            # 执行 SQL 语句
            self.execute(sql, values)
            # 获取查询结果的第一条数据
            data = self.cur.fetchone()
            return data[0]
        except:
            # 若查询失败，回滚事务
            self.conn.rollback()










