const filters=document.querySelector('#filters')
if(filters)filters.open=window.matchMedia('(min-width:951px)').matches
for(const b of document.querySelectorAll('[data-copy]')){
 b.onclick=async()=>{
 const text=b.dataset.copy||location.origin+location.pathname
 try{await navigator.clipboard.writeText(text);b.textContent='Copied'}
 catch{prompt('Copy',text)}
 }
}
for(const b of document.querySelectorAll('[data-confirm]')){
 b.onclick=()=>confirm(b.dataset.confirm)
}
const cover=document.querySelector('#id_cover')
if(cover)cover.onchange=()=>{
 const img=document.querySelector('#editorPreview')
 if(!cover.files.length)return
 if(cover.files[0].size>5242880){alert('Choose a photo up to 5 MB.');cover.value='';return}
 img.src=URL.createObjectURL(cover.files[0])
 img.hidden=false
}
const dashboardMenu=document.getElementById('dashboardMenu')
if(dashboardMenu)dashboardMenu.open=window.matchMedia('(min-width:781px)').matches

const bannerSwitch = document.querySelector('.switch-photo')
if (bannerSwitch) {
  bannerSwitch.hidden = false
  bannerSwitch.onclick = () => {
    for (const image of document.querySelectorAll('.hero-photo')) image.hidden = !image.hidden
  }
}
if (dashboardMenu) {
  const links = [...dashboardMenu.querySelectorAll('a')]
  const active = links.find(a => a.pathname + a.search === location.pathname + location.search)
    || links.find(a => /^\/admin\/(content|seo|pages)\//.test(a.pathname) && location.pathname.startsWith(a.pathname.split('/').slice(0,3).join('/') + '/'))
  if (active) active.setAttribute('aria-current', 'page')
}
const tones = {indigo:'#4f46e5',violet:'#7c3aed',blue:'#1d4ed8',teal:'#0f766e',plum:'#992463',navy:'#243e75'}
for (const field of document.querySelectorAll('.cms #id_primary, .cms #id_secondary')) {
  const chip = document.createElement('span')
  chip.className = 'swatch'
  chip.setAttribute('aria-hidden','true')
  field.after(chip)
  field.onchange = () => { chip.style.backgroundColor = tones[field.value] }
  field.onchange()
}
const socialHosts = {
  id_youtube:['youtube.com','youtu.be'], id_instagram:['instagram.com'],
  id_whatsapp:['wa.me','whatsapp.com'], id_telegram:['t.me','telegram.me']
}
for (const preview of document.querySelectorAll('[data-preview-link]')) {
  const field = document.getElementById(preview.dataset.previewLink)
  function updateLink() {
    preview.hidden = true
    preview.removeAttribute('href')
    try {
      const url = new URL(field.value.trim())
      if (url.protocol !== 'https:' || url.username || url.password || url.port) return
      if (!socialHosts[field.id].some(h => url.hostname===h || url.hostname.endsWith('.'+h))) return
      preview.href = url.href
      preview.hidden = false
    } catch { /* The form reports invalid addresses on save. */ }
  }
  field.addEventListener('input', updateLink)
  updateLink()
}
const toolbar = document.querySelector('.editor-tools')
if (toolbar) {
  toolbar.hidden = false
  const box = document.getElementById('id_body')
  for (const button of toolbar.querySelectorAll('[data-tool]')) {
    button.onclick = () => {
      const start = box.selectionStart, end = box.selectionEnd
      const selected = box.value.slice(start,end)
      const tool = button.dataset.tool
      let result = selected
      if (tool === 'link') {
        const label = selected || prompt('Link text')
        if (!label) return
        const url = prompt('Full HTTPS address')
        if (!url) return
        if (!/^https:\/\/[^\s()]+$/.test(url)) return alert('Use a full https:// address without spaces or brackets.')
        result = '[' + label + '](' + url + ')'
      } else {
        const prefix = tool === 'heading' ? '## ' : tool === 'list' ? '- ' : ''
        result = (start ? '\n\n' : '') + (selected || (tool === 'heading' ? 'Heading' : 'Text')).split('\n').map(t => prefix + t.replace(/^(## |- )/, '')).join('\n') + '\n\n'
      }
      box.setRangeText(result,start,end,'select')
      box.focus()
    }
  }
}
