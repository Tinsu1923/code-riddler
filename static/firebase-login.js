const status = document.getElementById('login-status');
const controls = [...document.querySelectorAll('#google-login, #facebook-login, #twitter-login, #email-login button')];
const setBusy = (busy) => controls.forEach(button => { button.disabled = busy; });

setBusy(true);
try {
  const {initializeApp} = await import('https://www.gstatic.com/firebasejs/12.0.0/firebase-app.js');
  const {
    getAuth, GoogleAuthProvider, FacebookAuthProvider, TwitterAuthProvider,
    signInWithPopup, signInWithEmailAndPassword, createUserWithEmailAndPassword,
    signOut, setPersistence, inMemoryPersistence,
  } = await import('https://www.gstatic.com/firebasejs/12.0.0/firebase-auth.js');
  const config = JSON.parse(document.getElementById('firebase-config').textContent);
  const auth = getAuth(initializeApp(config));
  await setPersistence(auth, inMemoryPersistence);

  async function finishSignIn(signIn) {
    setBusy(true);
    status.textContent = 'Signing in…';
    try {
      const result = await signIn();
      const token = await result.user.getIdToken();
      const response = await fetch('/auth/firebase/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value},
        body: JSON.stringify({idToken: token}),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || 'Unable to sign in.');
      await signOut(auth);
      window.location.assign(body.redirect);
    } catch (error) {
      status.textContent = error.message;
      setBusy(false);
    }
  }

  for (const [id, Provider] of [
    ['google-login', GoogleAuthProvider],
    ['facebook-login', FacebookAuthProvider],
    ['twitter-login', TwitterAuthProvider],
  ]) {
    document.getElementById(id).onclick = () => finishSignIn(() => signInWithPopup(auth, new Provider()));
  }
  document.getElementById('email-login').onsubmit = event => {
    event.preventDefault();
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    const method = event.submitter?.value === 'register' ? createUserWithEmailAndPassword : signInWithEmailAndPassword;
    finishSignIn(() => method(auth, email, password));
  };
  setBusy(false);
} catch {
  status.textContent = 'Could not load sign-in. Check your connection and reload.';
}
