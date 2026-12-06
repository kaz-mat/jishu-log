import type { ErrorKey } from '../api/errors.ts'

export const ja = {
  nav: {
    label: 'メインメニュー',
    timer: '計測',
    dashboard: 'ダッシュボード',
    dashboardShort: '集計',
    records: '記録',
    categories: 'カテゴリ',
    settings: '設定',
  },
  theme: {
    toLight: 'ライトモードに切り替える',
    toDark: 'ダークモードに切り替える',
  },
  common: {
    comingSoon: 'この画面は準備中です。',
  },
  auth: {
    email: 'メールアドレス',
    password: 'パスワード',
    passwordHint: '8〜128文字',
    login: 'ログイン',
    register: '登録する',
    registerTitle: 'ユーザー登録',
    toRegister: '初めての方はこちら（ユーザー登録）',
    toLogin: '登録済みの方はこちら（ログイン）',
    logout: 'ログアウト',
    sending: '送信中…',
  },
  validation: {
    emailRequired: 'メールアドレスを入力してください。',
    emailFormat: 'メールアドレスの形式で入力してください。',
    passwordRequired: 'パスワードを入力してください。',
    passwordLength: 'パスワードは8〜128文字で入力してください。',
  },
  // API の code ごとの文章。satisfies で、code の抜けを型チェックで見つける
  errors: {
    not_authenticated: 'ログインし直してください。',
    invalid_credentials: 'メールアドレスかパスワードが違います。',
    category_not_found: 'カテゴリが見つかりません。',
    session_not_found: '記録が見つかりません。',
    email_already_registered: 'このメールアドレスは登録済みです。',
    category_name_taken: '同じ名前のカテゴリがあります。',
    category_has_sessions: '記録があるカテゴリは削除できません。代わりにアーカイブしてください。',
    timer_already_running: 'すでに計測中です。',
    timer_not_running: '計測中の記録がありません。',
    session_overlap: '他の記録と時間が重なっています。',
    category_archived: 'アーカイブしたカテゴリには記録できません。',
    end_not_after_start: '終了は開始より後にしてください。',
    session_too_long: '1件の記録は24時間までです。',
    time_in_future: '未来の時刻は登録できません。',
    cannot_resume_session: '終了した記録は計測中に戻せません。',
    invalid_period: '期間の開始が終了より後になっています。',
    period_too_long: '期間は366日までです。',
    validation_error: '入力内容を確認してください。',
    network: 'API に接続できません。通信の状態を確認してください。',
    unknown: 'エラーが発生しました。時間をおいて、もう一度お試しください。',
  } satisfies Record<ErrorKey, string>,
}

export type Translation = typeof ja
