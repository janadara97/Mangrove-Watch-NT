// Fill patterns so gain and loss differ by more than colour:
//   gain = light teal with dark diagonal hatching
//   loss = dark orange with light dots

export const COLORS = {
  mangroveFill: '#2E7D4F',
  mangroveLine: '#1B4D30',
  gainFill: '#5DBDBA',
  gainLine: '#0B5E66',
  gainText: '#0B6E77',
  lossFill: '#B9530C',
  lossLine: '#6E2F05',
  lossText: '#B34E0A',
};

function makePattern(kind, size = 8) {
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const g = canvas.getContext('2d');

  if (kind === 'gain') {
    g.fillStyle = COLORS.gainFill;
    g.fillRect(0, 0, size, size);
    g.strokeStyle = COLORS.gainLine;
    g.lineWidth = 2;
    g.beginPath();
    // three strokes so the hatch tiles seamlessly
    g.moveTo(0, size); g.lineTo(size, 0);
    g.moveTo(-2, 2); g.lineTo(2, -2);
    g.moveTo(size - 2, size + 2); g.lineTo(size + 2, size - 2);
    g.stroke();
  } else {
    g.fillStyle = COLORS.lossFill;
    g.fillRect(0, 0, size, size);
    g.fillStyle = '#FBE3CF';
    g.beginPath();
    g.arc(size / 2, size / 2, 1.6, 0, Math.PI * 2);
    g.fill();
  }
  return g.getImageData(0, 0, size, size);
}

export function addPatterns(map) {
  if (!map.hasImage('gain-pattern')) map.addImage('gain-pattern', makePattern('gain'));
  if (!map.hasImage('loss-pattern')) map.addImage('loss-pattern', makePattern('loss'));
}
