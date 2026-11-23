const count = document.getElementById('id_riddles-TOTAL_FORMS');
const button = document.getElementById('add-riddle');
button.disabled = Number(count.value) >= 10;
button.addEventListener('click', () => {
  const index = Number(count.value);
  if (index >= 10) return;
  const html = document.getElementById('empty-riddle').innerHTML.replaceAll('__prefix__', index);
  document.getElementById('riddle-forms').insertAdjacentHTML('beforeend', html);
  count.value = index + 1;
  button.disabled = Number(count.value) >= 10;
});
