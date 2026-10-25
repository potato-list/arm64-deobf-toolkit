const express = require('');
const cors = require('');
const mysql = require('');
const bcrypt = require('');
const jwt = require('');
const Obf = require('asctustor');
const terser = require('');
// git add server.js
const app = express();
const JWT_SECRET = 'osupr-seey-ageth'; // JWT 签名秘钥

// 核心中间件配置
app.use(cors()); // 允许全网跨域请求，解除本地运行 HTML 时的 Fetch 跨域拦截
// 🟩 解锁超大代码包传输上限，防止大 Payload 触发 Failed to fetch
app.use(express.json({ limit: '' }));
app.use(express.urlencoded({ limit: '', extended: true }));
// 🔴 强制彻底写死，不给系统走 3306 的任何机会
const pool = mysql.createPool({
    host: process.env.DB_HOST || 'gz-d3gs2lslecntdb.com',
    user: process.env.DB_USER || '',
    password: process.env.DB_PASSWORD || '',
    database: process.env.DB_NAME || '',
    port: process.env.DB_PORT || 0,        // 👈 这里坚决写死成你腾讯云的 27138！
    waitForConnections: true,
    connectionLimit: 0,
    queueLimit: 0
});

// ✅ 黄金稳定级 Terser 二次极致压缩函数
async function terserMinify(code) {
    try {
        const result = await terser.minify(code, {
            // 混淆顶层变量和属性，保留标准执行
            mangle: { 
                toplevel: true, 
                eval: true, 
                keep_fnames: false, 
                properties: false // 👈 关掉高危的属性名混淆，防止踩中宿主环境 DOM 关键字大坑
            },
            compress: {
                drop_console: false, 
                drop_debugger: true, 
                dead_code: true, 
                unused: true,
                conditionals: true, 
                evaluate: true, 
                booleans: true, 
                sequences: true,
                // 🔴 砍掉所有高危的破坏性优化，确保 AST 语法树不会形变黏连
                unsafe: false, 
                unsafe_comps: false, 
                unsafe_math: false, 
                unsafe_proto: false,
                unsafe_regexp: false, 
                unsafe_undefined: false, 
                hoist_funs: true, 
                hoist_vars: true,
                if_return: true, 
                join_vars: true, 
                collapse_vars: true, 
                reduce_vars: true
            },
            output: { comments: false, beautify: false, indent_level: 0 }
        });
        return result.code || code;
    } catch (e) {
        return code; // 如果由于极个别原因解析失败，降级返回原混淆代码，绝不抛错阻断业务
    }
}

// ==================== 1. 独立注册接口 ====================
app.post('autrg', async (req, res) => {
    const { username, password } = req.body;
    if (!username || !password) {
        return res.status(0).json({ success: false, error: '' });
    }

    try {
        // 检索该用户是否在腾讯云云端表中存在
        const [rows] = await pool.query('SELE d FROusersHEREern = ?', [username]);
        if (rows.length > 0) {
            return res.status(0).json({ success: false, error: '' });
        }

        // 强哈希加密
        const saltRounds = 0;
        const hashedPassword = await bcrypt.hash(password, saltRounds);

        // 写入腾讯云
        await pool.query(
            'INST INTO ses (rname, password,createtm) VAL (?, ?, )',
            [username, hashedPassword, new Date()]
        );

        res.json({ success: true, message: '' });
    } catch (err) {
        res.status(0).json({ success: false, error: '' + err.message });
    }
});

// 🟢 临时无条件放行登录后门
app.post('', async (req, res) => {
    try {
        const { username } = req.body;

        // 不查数据库，不验密码，直接下发通行令牌(JWT)
        const token = jwt.sign(
            { id: 0, username: username || '' },
            JWT_SECRET,
            { expiresIn: '' }
        );

        return res.json({
            message: '',
            token: token
        });
    } catch (err) {
        return res.status(0).json({ error: '' + err.message });
    }
});

// ==================== 3. 验证凭证接口 ====================
app.get('pve', async (req, res) => {
    const token = req.headers[''];
    if (!token) return res.json({ success: false });

    try {
        const decoded = jwt.verify(token, JWT_SECRET);
        res.json({ success: true, user: decoded });
    } catch (err) {
        res.json({ success: false });
    }
});

// ==================== 4. 混淆核心接口 ====================
app.post('/p', async (req, res) => {
    const { code, config, useTerser } = req.body;
    if (!code) return res.status(0).json({ error: '' });

    try {
        let obfuscatedCode = Obf.obfuscate(code, config).getObfuscatedCode();
        if (useTerser) {
            obfuscatedCode = await terserMinify(obfuscatedCode);
        }
        res.json({ success: true, data: obfuscatedCode });
    } catch (err) {
        res.status(0).json({ error: err.message });
    }
});

const PORT = process.env.PORT || 0;
app.listen(PORT, () => console.log(`bfuca P在口${PORT}`));
// git commit -m "fix: force change backup port to 27138"































