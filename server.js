const express = require('express');
const multer = require('multer');
const path = require('path');

const app = express();
const PORT = 3000;

// Configure disk storage rules so uploaded books keep their original filenames
const storage = multer.diskStorage({
    destination: function (req, file, cb) {
        cb(null, './'); // Save files right here in your main project folder
    },
    filename: function (req, file, cb) {
        cb(null, file.originalname); 
    }
});

const upload = multer({ storage: storage });

// Send the HTML website to the user when they visit the homepage
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'index.html'));
});

// Process the incoming EPUB file sent from the HTML form dashboard
app.post('/upload', upload.single('book'), (req, res) => {
    if (!req.file) {
        return res.status(400).send('No file uploaded.');
    }
    res.send(`
        <div style="font-family: sans-serif; text-align: center; margin-top: 50px;">
            <h2 style="color: #2ecc71;">✅ Upload Successful!</h2>
            <p>"${req.file.originalname}" has been added to your library.</p>
            <a href="/" style="color: #3498db; text-decoration: none; font-weight: bold;">Upload another book</a>
        </div>
    `);
});

// Fire up the local network engine listener
app.listen(PORT, () => {
    console.log(`Web Dashboard active! Open browser to: http://localhost:${PORT}`);
});