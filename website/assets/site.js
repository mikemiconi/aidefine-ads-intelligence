'use strict';
const cases = Array.from(document.querySelectorAll('.case'));
function resetCase(item) {
  item.querySelector('.feedback').replaceChildren();
  for (const button of item.querySelectorAll('.answer')) {
    button.setAttribute('aria-pressed','false');
    button.classList.remove('solution');
    button.disabled = false;
  }
}
cases.forEach((item, index) => {
  const options = Array.from(item.querySelectorAll('.answer'));
  const correct = options[Number(item.dataset.solution)];
  const feedback = item.querySelector('.feedback');
  for (const choice of options) {
    choice.addEventListener('click', () => {
      const match = choice === correct;
      const panel = item.querySelector('template').content.cloneNode(true);
      const lead = panel.querySelector('strong');
      lead.textContent = (match ? document.body.dataset.ok : document.body.dataset.review) +
        ' ' + correct.lastChild.textContent;
      choice.setAttribute('aria-pressed', 'true');
      correct.classList.add('solution');
      for (const button of options) button.disabled = true;
      panel.querySelector('button').addEventListener('click', () => {
        const next = cases[(index + 1) % cases.length];
        resetCase(next);
        item.hidden = true;
        next.hidden = false;
        next.querySelector('h3').focus({preventScroll:true});
        next.scrollIntoView({block:'start'});
      });
      feedback.replaceChildren(panel);
      feedback.tabIndex = -1;
      feedback.focus({preventScroll:true});
      feedback.scrollIntoView({block:'nearest'});
    });
  }
});
const copy = document.querySelector('.copy');
copy.addEventListener('click', async () => {
  const message = document.querySelector('#copymsg');
  const code = document.querySelector('.copyline code');
  try {
    await navigator.clipboard.writeText(code.textContent);
    message.textContent = copy.dataset.done;
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(code);
    selection.removeAllRanges();
    selection.addRange(range);
    message.textContent = copy.dataset.help;
  }
});
