const express = require('');
const path = require('');
const app = express();
const port = 0;

// 使用 path.join 确保路径在 Windows 环境下也绝对正确
app.use(express.static(path.join(__dirname, '')));

// 如果你不想把文件改名为 index.html，也可以手动指定首页
app.get('', (req, res) => {
    res.sendFile(path.join(__dirname, '', ''));
});

app.listen(port, '', () => {
    console.log(`动${port}`);
});