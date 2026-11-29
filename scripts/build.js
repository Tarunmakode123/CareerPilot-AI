const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

console.log('Running next build...');
execSync('next build', { stdio: 'inherit' });

// Ensure both .next and frontend/.next exist so any Vercel configuration finds the output
const dotNext = path.resolve('.next');
const frontendDotNext = path.resolve('frontend', '.next');

if (fs.existsSync(dotNext)) {
  try {
    fs.mkdirSync(path.dirname(frontendDotNext), { recursive: true });
    fs.cpSync(dotNext, frontendDotNext, { recursive: true });
    console.log('Successfully synced build output to frontend/.next');
  } catch (err) {
    console.warn('Could not sync to frontend/.next:', err.message);
  }
}
