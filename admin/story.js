// Small, identical set of formatting controls for preview and publication.
// All user-supplied text is escaped. Raw HTML is reserved for existing advanced blocks.
export const escapeText = value => String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

export function story(text) {
  let html = '', list = false;
  for (const line of text.split(/\r?\n/)) {
    const item = line.startsWith('- ');
    if (list !== item) html += item ? '<ul>' : '</ul>';
    list = item;
    const tag = item ? 'li' : line.startsWith('## ') ? 'h2' : 'p';
    const source = escapeText(line.replace(/^(## |\- )/,''));
    const formatted = source.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|\*\*(.+?)\*\*/g,
      (_,label,url,bold) => bold ? '<strong>'+bold+'</strong>' : '<a href="'+url+'">'+label+'</a>');
    if (formatted) html += '<'+tag+'>'+formatted+'</'+tag+'>';
  }
  return html + (list ? '</ul>' : '');
}
