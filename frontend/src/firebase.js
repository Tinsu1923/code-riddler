// Firebase Auth setup. The web config is public by design (it ships to every browser),
// so the team's code-riddler values are the defaults. Override with VITE_FIREBASE_* in
// frontend/.env if the team switches projects.
import { initializeApp } from "firebase/app";
import {
  FacebookAuthProvider,
  GoogleAuthProvider,
  TwitterAuthProvider,
  createUserWithEmailAndPassword,
  getAuth,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
} from "firebase/auth";

const env = import.meta.env;

const firebaseConfig = {
  apiKey: env.VITE_FIREBASE_API_KEY || "AIzaSyDM-Z_rvTNPc5Ltki0XvRAJAD3nhrq1gnU",
  authDomain: env.VITE_FIREBASE_AUTH_DOMAIN || "code-riddler.firebaseapp.com",
  projectId: env.VITE_FIREBASE_PROJECT_ID || "code-riddler",
  storageBucket: env.VITE_FIREBASE_STORAGE_BUCKET || "code-riddler.firebasestorage.app",
  messagingSenderId: env.VITE_FIREBASE_MESSAGING_SENDER_ID || "924082824334",
  appId: env.VITE_FIREBASE_APP_ID || "1:924082824334:web:ce10c419ccfbd8503c15df",
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);

const providers = {
  google: () => new GoogleAuthProvider(),
  facebook: () => new FacebookAuthProvider(),
  twitter: () => new TwitterAuthProvider(),
};

export function signInWithProvider(name) {
  return signInWithPopup(auth, providers[name]());
}

export function signInWithEmail(email, password, isNewAccount) {
  return isNewAccount
    ? createUserWithEmailAndPassword(auth, email, password)
    : signInWithEmailAndPassword(auth, email, password);
}

export function watchUser(callback) {
  return onAuthStateChanged(auth, callback);
}

export function logOut() {
  return signOut(auth);
}

// Turn Firebase error codes into short messages for the login screen.
export function authErrorMessage(error) {
  const messages = {
    "auth/invalid-credential": "Email or password is incorrect.",
    "auth/wrong-password": "Email or password is incorrect.",
    "auth/user-not-found": "No account with that email. Choose Create account.",
    "auth/email-already-in-use": "That email already has an account. Choose Sign in.",
    "auth/weak-password": "Password must be at least 6 characters.",
    "auth/invalid-email": "Enter a valid email address.",
    "auth/popup-closed-by-user": "The sign-in window was closed before finishing.",
    "auth/cancelled-popup-request": "The sign-in window was closed before finishing.",
    "auth/popup-blocked": "The browser blocked the sign-in window. Allow pop-ups and try again.",
    "auth/account-exists-with-different-credential":
      "This email already signed in with a different provider. Use that one.",
  };
  return messages[error?.code] || error?.message || "Sign-in failed.";
}
