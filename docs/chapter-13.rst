================================
Authentication and authorization
================================

Strong authentication and authorization methods are
vital for a modern, multiuser web application.
While they are often used interchangeably, authentication and authorization
are separate processes: 

- Authentication confirms that users are who they say they are
- Authorization gives those users permission to access a resource


Authentication using Auth
-------------------------

py4web comes with an object ``Auth`` and a system of plugins for user
authentication. It has the same name as the
corresponding web2py one and serves the same purpose but the API and
internal design is very different.

The _scaffold application provides a guideline for its standard usage. By
default it uses a local SQLite database and allows creating new users,
login and logout. Notice that if you don't configure it, you have to manually
approve new users (by visiting the link logged on the console or
by directly editing the database).


To use the Auth object, import it, instantiate it, configure it, and
enable it:

.. code:: python

   from py4web.utils.auth import Auth
   auth = Auth(session, db)
   # (configure here)
   auth.enable()

The constructor only stores the session and database it should work
with — it does not perform any side effect. Auth data is kept in
``session['user']``; if a user is logged in, their id is stored in
``session['user']['id']``. The database is used for the
``auth_user`` table, which Auth creates automatically if it does not
already exist.

The default ``auth_user`` table has these fields:

-  ``username``
-  ``email``
-  ``password``
-  ``first_name``
-  ``last_name``
-  ``sso_id`` — used for single sign-on (see later).
-  ``action_token`` — used to verify email, block users, etc.
-  ``last_password_change`` — timestamp of the last password change.

Auth also adds these fields conditionally:

-  ``phone_number`` — added when ``Auth(use_phone_number=True)``.
-  ``past_passwords_hash`` — added when ``block_previous_password_num``
   is set, so old hashes can be checked at password change time.

The full ``Auth`` constructor accepts these keyword arguments
(defaults shown when notable):

-  ``session``, ``db`` — required.
-  ``define_tables=True`` — set to ``False`` to define tables yourself
   later via ``auth.define_tables()``.
-  ``sender=None`` — a ``Mailer`` (or any object with a ``.send``
   method) used for verification and password-reset emails.
-  ``use_username=True``, ``use_phone_number=False`` — toggle
   alternative login identifiers.
-  ``registration_requires_confirmation=True`` — require email
   verification before a registered user can log in.
-  ``registration_requires_approval=False`` — require manual approval
   (an admin flips ``action_token``) before a user can log in.
-  ``inject=True`` — inject ``user``, ``session`` and the path of
   common Auth actions into every template via the ``inject`` fixture.
-  ``extra_fields=[]``, ``extra_form_fields=[]`` — extra DB fields and
   extra fields that show up only in the registration/profile forms.
-  ``login_expiration_time=3600`` — seconds before the session is
   considered stale and the user is silently logged out.
-  ``password_complexity={"entropy": 50}`` — passed straight to PyDAL's
   ``IS_STRONG`` validator.
-  ``block_previous_password_num=None`` — refuse a new password if it
   matches one of the last *N* passwords (uses
   ``past_passwords_hash``).
-  ``allowed_actions=["all"]`` — restrict which auth flows are
   exposed; see below.
-  ``use_appname_in_redirects=None`` — when truthy, generated redirects
   include the app prefix.
-  ``password_in_db=True`` — store hashed passwords in
   ``auth_user.password``. Setting this to ``False`` makes Auth
   delegate authentication to plugins only.
-  ``two_factor_required=None``, ``two_factor_send=None``,
   ``two_factor_validate=None`` — callables that wire up custom
   two-factor flows.
-  ``template_args=None``, ``logger=None``, ``T=None`` — optional
   template extras, logger, and translator.

Most behavioural knobs not in the constructor live on
``auth.param``. The most useful ones are:

-  ``auth.param.formstyle`` — the style class used to render Auth
   forms (e.g. ``FormStyleBulma``, ``FormStyleBootstrap5``,
   ``FormStyleTailwind``).
-  ``auth.param.button_classes`` — CSS classes to apply to each Auth
   button (``sign-in``, ``sign-up``, ``submit``, …).
-  ``auth.param.messages`` — localisable strings shown in Auth pages.
-  ``auth.param.default_login_enabled`` — whether the username/password
   login flow is shown alongside any registered SSO plugins.
-  ``auth.param.exclude_extra_fields_in_register`` /
   ``auth.param.exclude_extra_fields_in_profile`` — names of extra
   fields that should not appear in the corresponding form.
-  ``auth.param.expose_all_models`` — expose the table-introspection
   ``all_models`` API endpoint.
-  ``auth.param.two_factor_tries`` — how many attempts the user gets
   before the two-factor challenge fails.
-  ``auth.param.login_after_registration`` — automatically log a user
   in once their registration is fully complete.
-  ``auth.param.login_allowed_ips``, ``auth.param.login_denied_ips``,
   ``auth.param.login_trusted_proxies`` — restrict logins by client
   address; see below.

The ``auth.enable()`` step creates and exposes the following RESTful
APIs (all under ``{appname}/auth/api/...``):

Public endpoints:

-  ``register`` (POST)
-  ``login`` (POST)
-  ``request_reset_password`` (POST)
-  ``reset_password`` (POST)
-  ``verify_email`` (GET, POST)
-  ``all_models`` (GET) — table introspection, only when
   ``auth.param.expose_all_models`` is true.
-  ``config`` (GET) — public configuration consumed by the bundled
   ``auth.html`` Vue component.

Endpoints that require a logged-in user:

-  ``logout`` (GET, POST)
-  ``profile`` (GET, POST)
-  ``change_password`` (POST)
-  ``change_email`` (POST)
-  ``unsubscribe`` (POST)

Auth UI
~~~~~~~

You can create your own web UI to login users using the above APIs but
py4web provides one as an example, implemented in the following files:

-  \_scaffold/templates/auth.html
-  \_scaffold/templates/layout.html


The key section is in ``layout.html`` where (using the no.css framework) the menu actions are defined:

.. code-block:: html
   :linenos:

   <ul>
      [[if globals().get('user'):]]
      <li>
      <a class="navbar-link is-primary">
         [[=globals().get('user',{}).get('email')]]
      </a>
      <ul>
         <li><a href="[[=URL('auth/profile')]]">Edit Profile</a></li>
         [[if 'change_password' in globals().get('actions',{}).get('allowed_actions',{}):]]
            <li><a href="[[=URL('auth/change_password')]]">Change Password</a></li>
         [[pass]]
         <li><a href="[[=URL('auth/logout')]]">Logout</a></li>
      </ul>
      </li>
      [[else:]]
      <li>
      Login
      <ul>
         <li><a href="[[=URL('auth/register')]]">Sign up</a></li>
         <li><a href="[[=URL('auth/login')]]">Log in</a></li>
      </ul>
      </li>
      [[pass]]
   </ul>


The menu is dynamic: on line 2 there is a check if the user is already defined
(i.e. if the user has already logged on). In this case the email is shown in the
top menu, plus the menu options ``Edit Profile``, ``Change Password`` (optional) and
``Logout``.
Instead, if the user is not already logged on, from line 15 there are
only the corresponding menu options allowed: ``Sign up`` and ``Log in``.

Every menu option then redirects the user to the corresponding standard URL,
which in turn activates the Auth action.


Using Auth inside actions
~~~~~~~~~~~~~~~~~~~~~~~~~

There two ways to use the Auth object in an action.

The first one does not force a login.  With ``@action.uses(auth)``
we tell py4web that this action should have information about the user, 
trying to parse the session for a user session.

.. code:: python

   @action('index')
   @action.uses(auth)
   def index():
       user = auth.get_user()
       return 'hello {first_name}'.format(**user) if user else 'not logged in'

The second one forces the login if needed:

.. code:: python

   @action('index')
   @action.uses(auth.user)
   def index():
       user = auth.get_user()
       return 'hello {first_name}'.format(**user)

Here ``@action.uses(auth.user)`` tells py4web that this action requires
a logged in user and should redirect to login if no user is logged in.

Custom actions after Auth events
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

After every Auth event, like: password_reset, login, register, verify_email, etc, it is possible to trigger an action.
For example, to redirect a user to specific page after sign up and successfully email verification, we can do the following:

In ``common.py``:

.. code:: python

   # function triggered after a sign-up that requires email verification.
   # The first argument is the Form (or None for verify_email);
   # the second is the user row dict.
   def after_register_callback(form, user):
       redirect(URL('pending_registration'))

   # function triggered after a successful email verification.
   def after_verify_email_callback(form, user):
       redirect(URL('success_verification'))


In the ``Auth`` section before auth.define_tables() or auth.fix_actions(), add:

.. code:: python
   # custom action after email verification
   auth.on_accept['verify_email'] = after_verify_email_callback
   auth.on_accept['register'] = after_register_callback
   

Example:

.. code:: python
   # #######################################################
   # Instantiate the object and actions that handle auth
   # #######################################################
   auth = Auth(session, db, define_tables=False)
   auth.use_username = False
   auth.param.registration_requires_confirmation = settings.VERIFY_EMAIL #False
   auth.param.registration_requires_approval = settings.REQUIRES_APPROVAL #False
   auth.param.login_after_registration = settings.LOGIN_AFTER_REGISTRATION #False
   auth.param.allowed_actions = settings.ALLOWED_ACTIONS
   auth.param.login_expiration_time = 3600
   auth.param.password_complexity = {"entropy": 50}
   auth.param.block_previous_password_num = 3
   auth.param.default_login_enabled = settings.DEFAULT_LOGIN_ENABLED #True
   
   auth.on_accept['verify_email'] = after_verify_email_callback
   auth.on_accept['register'] = after_register_callback

   auth.define_tables()
   auth.fix_actions()


Restrict logins by IP address
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Logins can be limited to some client addresses, given as lists of IPs
and/or CIDR ranges (IPv4 or IPv6). For example in ``common.py``:

.. code:: python

   auth.param.login_allowed_ips = ["192.168.1.0/24", "203.0.113.7"]
   auth.param.login_denied_ips = ["192.168.1.66"]

-  If ``login_allowed_ips`` is set, only those addresses can log in. If it
   is ``None`` or empty, every address not denied can.
-  ``login_denied_ips`` takes precedence over ``login_allowed_ips``.
-  The check applies to every kind of login (password, API, plugins). It is
   made at login only: users already logged in and API tokens are not
   affected.
-  An invalid entry raises an error at login instead of being ignored.

If py4web runs behind a reverse proxy, every request comes from the
address of the proxy, and the client address must be read from the
``X-Forwarded-For`` header. Since clients can forge that header it is
ignored unless you say how many proxies are in front of py4web:

.. code:: python

   auth.param.login_trusted_proxies = 1

Each proxy must append to the header, for example in nginx with
``proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;``, and
py4web must not be reachable except through them.


Customize Auth messages
~~~~~~~~~~~~~~~~~~~~~~~

Every form and action message has a standard text for labels, buttons, and emails; however, these can be customized by overriding the values.

For example in ``settings.py`` you can add:

.. code:: python
   MESSAGES = {
        
    "verify_email": {
        "subject": "Please confirm your email address",
        "body": "Hi {first_name},\n\nThank you for joining us! To activate your account, simply click the link below:\n\n{link}\n\nIf you didn’t create an account, please ignore this email.\n\nBest regards,\nThe Team"
    },

    "reset_password": {
        "subject": "Reset your password",
        "body": "Hello {first_name},\n\nWe received a request to reset your password. Click the link below to choose a new one:\n\n{link}\n\nIf you didn’t request this, please ignore the email or contact support.\n\nThanks,\nSupport Team"
    },

    "unsubscribe": {
        "subject": "You’re unsubscribed",
        "body": "Hi {first_name},\n\nWe’re sorry to see you go. You’ve been removed from our mailing list and will no longer receive emails.\n\nIf you change your mind, feel free to re‑subscribe anytime by visiting our website.\n\nThank you for having been with us.\n\nBest,\nThe Team"
    },
        "flash": {
            "user-registered": "User registered",
            "password-reset-link-sent": "Password reset link sent",
            "password-changed": "Password changed",
            "profile-saved": "Profile saved",
            "user-logout": "User logout",
            "email-verified": "Email verified",
            "link-expired": "Link invalid or expired",
            "login-required": "Login required",
        },
        "labels": {
            "username": "Username",
            "email": "Email",
            "first_name": "First Name",
            "last_name": "Last Name",
            "phone_number": "Phone Number",
            "username_or_email": "Username or Email",
            "password": "Password",
            "new_password": "New Password",
            "old_password": "Old Password",
            "login_password": "Password",
            "password_again": "Password (again)",
            "created_on": "Created On",
            "created_by": "Created By",
            "modified on": "Modified On",
            "modified by": "Modified By",
            "two_factor": "Authentication Code",
        },
        "buttons": {
            "lost-password": "Lost Password",
            "register": "Register",
            "request": "Request",
            "sign-in": "Sign In",
            "sign-up": "Sign Up",
            "submit": "Submit",
        },
        "errors": {
            "registration_is_pending": "Registration is pending",
            "account_is_blocked": "Account is blocked",
            "account_needs_to_be_approved": "Account needs to be approved",
            "invalid_credentials": "Invalid Credentials",
            "invalid_token": "invalid token",
            "password_doesnt_match": "Password doesn't match",
            "invalid_current_password": "invalid current password",
            "new_password_is_the_same_as_previous_password": "new password is the same as previous password",
            "new_password_was_already_used": "new password was already used",
            "invalid": "invalid",
            "no_post_payload": "no post payload",
            "two_factor": "Verification code does not match",
            "two_factor_max_tries": "Two factor max tries exceeded",
        },
    }

    BUTTON_CLASSES = {
        "lost-password": "white",
        "register": "white",
        "request": "white",
        "sign-in": "white",
        "sign-up": "white",
        "submit": "white",
    }


In ``common.py`` in Auth section you need to add: **auth.param.messages = settings.AUTH_MESSAGES**
   
.. code:: python
   auth.param.registration_requires_confirmation = settings.VERIFY_EMAIL
   auth.param.registration_requires_approval = settings.REQUIRES_APPROVAL
   auth.param.login_after_registration = settings.LOGIN_AFTER_REGISTRATION
   auth.param.allowed_actions = settings.ALLOWED_ACTIONS
   auth.param.login_expiration_time = 3600
   auth.param.password_complexity = {"entropy": settings.PASSWORD_ENTROPY}
   auth.param.block_previous_password_num = 3
   auth.param.default_login_enabled = settings.DEFAULT_LOGIN_ENABLED

   #Auth messages
   auth.param.messages = settings.AUTH_MESSAGES

   auth.define_tables()
   auth.fix_actions()
   auth.logger = logger

   flash = auth.flash


Sending email through Auth
~~~~~~~~~~~~~~~~~~~~~~~~~~

Several Auth flows need to send email — registration confirmation,
password reset, two-factor codes, and so on. Auth delegates that to
whatever object is assigned to ``auth.sender``; it must expose a
``.send(to, subject, body, sender=None)`` method.

py4web ships ``py4web.utils.mailer.Mailer``, a thin SMTP wrapper used
by every scaffold-derived app (e.g. ``apps/fadebook/common.py``):

.. code:: python

   from py4web.utils.mailer import Mailer

   if settings.SMTP_SERVER:
       auth.sender = Mailer(
           server=settings.SMTP_SERVER,    # e.g. "smtp.gmail.com:587"
           sender=settings.SMTP_SENDER,    # default From address
           login=settings.SMTP_LOGIN,      # "user:password"
           tls=settings.SMTP_TLS,
           ssl=settings.SMTP_SSL,
       )

If ``auth.sender`` is left as ``None`` (the default), the email body
is logged to the console — useful in development. In production, set
``auth.sender`` to a real ``Mailer``, or supply a custom object that
forwards messages through SES, SendGrid, etc.


Authentication with CAPTCHA
~~~~~~~~~~~~~~~~~~~~~~~~~~~

CAPTCHAs are essential security measures that prevent automated bot abuse on public forms. 
To implement Google reCAPTCHA or hCAPTCHA in your authentication form, follow these steps:

Enabling Google reCAPTCHA
^^^^^^^^^^^^^^^^^^^^^^^^^

In ``settings.py`` add your keys:

.. code:: python

   RECAPTCHA_API_SECRET_V3 = "your_recaptcha_secret_key_v3"
   RECAPTCHA_API_KEY_V3 = "your_recaptcha_site_key_v3"

   RECAPTCHA_API_KEY_V2 = "your_recaptcha_site_key_v2"
   RECAPTCHA_API_SECRET_V2 = "your_recaptcha_secret_key_v2"


In ``common.py`` add:

.. code:: python

   #import the functionality
   from . import settings
   from py4web.utils.recaptcha import ReCaptcha

   # To use recaptcha v3 
   recaptcha = ReCaptcha(settings.RECAPTCHA_API_KEY_V3, settings.RECAPTCHA_API_SECRET_V3, "v3")
   or 
   # To use  recaptcha v2 
   recaptcha = ReCaptcha(settings.RECAPTCHA_API_KEY_V2, settings.RECAPTCHA_API_SECRET_V2, "v2")


   # in the section that auth is defined
   # Example:
   auth = Auth(session, db, define_tables=False)

   # Add this line at the end of auth declaration to enable recaptcha on login, register and request_reset_password forms.
   # or enable it on the action that you want by specifying the action name
   
   #Example:

   auth.extra_form_fields = {"login": [recaptcha.field], "register": [recaptcha.field], "request_reset_password": [recaptcha.field], }


   #In section where auth is enabled, add the recaptcha fixture
   # Example:

   # #######################################################
   # Enable authentication line
   # #######################################################
   auth.enable(uses=(session, T, db, recaptcha.fixture),env=dict(T=T))

Finally in ``auth.html`` add:

.. code:: python
   [[=globals().get("form","")]]
   [[=recaptcha]]


After completing these steps, the reCAPTCHA field will be added to the login, register, and request_reset_password forms.

Enabling hCAPTCHA
^^^^^^^^^^^^^^^^^

in ``settings.py`` add your HCAPTCHA_SITE_KEY and HCAPTCHA_SECRET_KEY:

.. code:: python
   HCAPTCHA_SITE_KEY = "your_hcaptcha_site_key"
   HCAPTCHA_SECRET_KEY = "your_hcaptcha_secret_key"
      

In ``common.py`` add:

.. code:: python
   #import the functionality
   from . import settings
   from py4web.utils.hcaptcha import Hcaptcha

   hcaptcha = Hcaptcha(settings.HCAPTCHA_SITE_KEY, settings.HCAPTCHA_SECRET_KEY)
   

   # in the section that auth is defined
   # Example:
   auth = Auth(session, db, define_tables=False)

   # Add this line at the end of auth declaration to enable hcaptcha on login, register and request_reset_password forms.
   # or enable it on the action that you want by specifying the action name
   
   #Example:
   auth.extra_form_fields = {"login": [hcaptcha.field], "register": [hcaptcha.field], "request_reset_password": [hcaptcha.field], }

   #In section where auth is enabled, add the hcaptcha fixture
   # Example:

   # #######################################################
   # Enable authentication
   # #######################################################
   auth.enable(uses=(session, T, db, hcaptcha.fixture),env=dict(T=T))


Finally in ``auth.html`` add:

.. code:: python
	  
   [[=globals().get("form","")]]
   [[=hcaptcha]]

After completing these steps, the hCAPTCHA field will be added to the login, register, and request_reset_password forms.



Two Factor Authentication
~~~~~~~~~~~~~~~~~~~~~~~~~

Two factor authentication (or Two-step verification) is a way of improving authentication security.
When activated an extra step is added in the login process. In the first step, users are shown the
standard username/password form. If they successfully pass this challenge by submitting the correct 
username and password, and two factor authentication is enabled for the user, the server will
present a second form before logging them in.

There are a few Auth settings available to control how two factor authentication works.

The following can be specified on Auth instantiation:

- ``two_factor_required``
- ``two_factor_send``
- ``two_factor_validate``

two_factor_required
^^^^^^^^^^^^^^^^^^^

When you pass a method name to the ``two_factor_required`` parameter you are telling py4web to call
that method to determine whether or not this login should be use or bypass two factor authentication.
If your method returns True, then this login requires two factor.  If it returns False, two factor authentication 
is bypassed for this login.

Sample ``two_factor_required`` method

This example shows how to allow users that are on a specific network.

.. code:: python

   def user_outside_network(user, request):
       import ipaddress

       networks = ["10.10.0.0/22"]

       ip_list = []
       for range in networks:
           ip_list.extend(ipaddress.IPv4Network(range))

       if ipaddress.IPv4Address(request.remote_addr) in ip_list:
           #  if the client address is in the network address list, then do NOT require MFA
           return False

       return True

two_factor_send
^^^^^^^^^^^^^^^

When two factor authentication is active, py4web can generate a 6 digit code (using random.randint) and
makes it possible to send it to the user. How this code is sent, is up to you. The ``two_factor_send``
argument to the Auth class allows you to specify the method that sends the two factor code to the user.

This example shows how to send an email with the two factor code:

.. code:: python

   def send_two_factor_email(user, code):
       try:
           auth.sender.send(
               to=[user.email],
               subject=f"Two factor login verification code",
               body=f"Your verification code is {code}",
               sender="from_address@youremail.com",
           )
       except Exception as e:
           print(e)
       return code

Notice that this method takes two arguments: the current user, and the code to be sent.
Also notice this method can override the code and return a new one.

.. code:: python

   auth.param.two_factor_required = user_outside_network
   auth.param.two_factor_send = send_two_factor_email

two_factor_validate
^^^^^^^^^^^^^^^^^^^

By default, py4web will validate the user input in the two factor form by comparing the code entered
by the user with the code generated and sent using ``two_factor_send``. However, sometimes it may be
useful to define a custom validation of this user-entered code. For instance, if one would like to use the
TOTP (or the Time-Based One-Time-Passwords) as the two factor authentication method, the validation
requires comparing the code entered by the user with the value generated at the same time at the server side.
Hence, it is not sufficient to generate that value earlier when showing the form (using for instance 
``two_factor_send`` method), because by the time the user submits the form, the current valid value may
already be different. Instead, this value should be 
generated when validating the form submitted by the user. 

To accomplish such custom validation, the ``two_factor_validate`` method is available. It takes two arguments:

  - the current user
  - the code that was entered by the user into the two factor authentication form
  
The primary use-case for this method is validation of time-based passwords.

This example shows how to validate a time-based two factor code:

.. code:: python

   def validate_code(user, code):
      try:
         # get the correct code from an external function
         correct_code = generate_time_based_code(user_id)
      except Exception as e:
         # return None to indicate that validation could not be performed
         return None
      
      # compare the value entered in the auth form with the correct code
      if code == correct_code:
         return True
      else:
         return False

The ``validate_code`` method must return one of three values:

- ``True`` - if the validation succeeded,
- ``False`` - if the validation failed,
- ``None`` - if the validation was not possible for any reason

Notice that - if defined - this method is _always_ called to validate the two factor
authentication form. It is up to you to decide what kind of validation it does. If the returned value is ``True``,
the user input will be accepted as valid. If the returned value is ``False`` then the user input will be
rejected as invalid, number of tries will be decreased by one, and user will be asked to try again.
If the returned value is ``None`` the user input will be checked against the code generated with the use
of ``two_factor_send`` method and the final result will depend on that comparison. In this case authentication
will fail if ``two_factor_send`` method was not defined, and hence no code was sent to the user.

.. code:: python

   auth.param.two_factor_validate = validate_code

two_factor_tries
^^^^^^^^^^^^^^^^

By default, the user has 3 attempts to pass two factor authentication. You can override this after using:

.. code:: python

   auth.param.two_factor_tries = 5

Once this is all setup, the flow for two factor authentication is:

- present the login page
- upon successful login and user passes two_factor_required
   - redirect to py4web auth/two_factor endpoint
   - if ``two_factor_send`` method has been defined:
      - generate 6 digit verification code 
      - call ``two_factor_send`` to send the verification code to the user
   - display verification page where user can enter their code
   - if ``two_factor_validate`` method has been defined - call it to validate the user-entered code
   - upon successful verification, take user to _next_url that was passed to the login page

Important! If you filtered ``ALLOWED_ACTIONS`` in your app, make sure to whitelist the "two_factor" action
so not to block the two factor API.


Auth Plugins
~~~~~~~~~~~~

Plugins are defined in “py4web/utils/auth_plugins” and they have a
hierarchical structure. Some are exclusive and some are not. For example,
default, LDAP, PAM, and SAML are exclusive (the developer has to pick
one). Default, Google, Facebook, and Twitter OAuth are not exclusive
(the developer can pick them all and the user gets to choose using the
UI).

The ``<auth/>`` components will automatically adapt to display login
forms as required by the installed plugins.

In the _scaffold/settings.py and _scaffold/common.py files you can see
the default settings for the supported plugins. 

PAM
^^^

Configuring PAM is the easiest:

.. code:: python

   from py4web.utils.auth_plugins.pam_plugin import PamPlugin
   auth.register_plugin(PamPlugin())

This one like all plugins must be imported and registered.
The constructor of this plugins does not require any
arguments (where other plugins do).

The ``auth.register_plugin(...)`` **must** come before the
``auth.enable()`` since it makes no sense to expose APIs before desired
plugins are mounted.

.. note::

   by design PAM authentication using local users works fine only if py4web is run by root.
   Otherwise you can only authenticate the specific user that runs the py4web process.


LDAP
^^^^

This is a common authentication method, especially using Microsoft Active Directory in enterprises.

.. code:: python

   from py4web.utils.auth_plugins.ldap_plugin import LDAPPlugin
   LDAP_SETTING = {
       'mode': 'ad',
       'server': 'my.domain.controller',
       'base_dn': 'cn=Users,dc=domain,dc=com'
   }
   auth.register_plugin(LDAPPlugin(**LDAP_SETTINGS))

.. warning::
   
   it needs the python-ldap module. On Ubuntu, you should also install some developer's libraries
   in advance with ``sudo apt-get install libldap2-dev libsasl2-dev``.


OAuth2 with Google
^^^^^^^^^^^^^^^^^^

.. code:: python

   from py4web.utils.auth_plugins.oauth2google import OAuth2Google # TESTED
   auth.register_plugin(OAuth2Google(
       client_id=CLIENT_ID,
       client_secret=CLIENT_SECRET,
       callback_url='auth/plugin/oauth2google/callback'))

The client id and client secret must be provided by Google.

By default, Google OAuth stores the user's first name, last name, and email in the auth_user table—but not the profile picture.
You can include the profile picture URL with just few lines of code added to common.py.

.. code:: python

   from py4web.utils.auth_plugins.oauth2google import OAuth2Google  # TESTED
   ...
   auth = Auth(session, db, define_tables=False)
   auth.extra_auth_user_fields = [
      Field('profile_picture', 'text', readable=False, writable=False)
   ]
   ...
   OAuth2Google.maps['profile_picture'] = 'picture'

Once the profile picture URL is stored in auth_user, you can easily use it along with other user information.


OAuth2 with Facebook
^^^^^^^^^^^^^^^^^^^^

.. code:: python

   from py4web.utils.auth_plugins.oauth2facebook import OAuth2Facebook # UNTESTED
   auth.register_plugin(OAuth2Facebook(
       client_id=CLIENT_ID,
       client_secret=CLIENT_SECRET,
       callback_url='auth/plugin/oauth2google/callback'))

The client id and client secret must be provided by Facebook.

OAuth2 with Discord
^^^^^^^^^^^^^^^^^^^

.. code:: python

    from py4web.utils.auth_plugins.oauth2discord import OAuth2Discord
    auth.register_plugin(OAuth2Discord(
        client_id=DISCORD_CLIENT_ID,
        client_secret=DISCORD_CLIENT_SECRET,
        callback_url="auth/plugin/oauth2discord/callback"))

To obtain a Discord client ID and secret, create an application at https://discord.com/developers/applications.
You will also have to register your OAuth2 redirect URI in your created application, in the form of
``http(s)://<your host>/<your app name>/auth/plugin/oauth2discord/callback``

.. note::
    As Discord users have no concept of first/last name, the user in the auth table will contain the
    Discord username as the first name and discriminator as the last name.


Passkey (WebAuthn)
^^^^^^^^^^^^^^^^^^

To enable passkey login (Touch ID, Face ID, Windows Hello, hardware security keys, and any other authenticator supported by the browser), configure the following:

.. note::
   The site must be served over HTTPS with a certificate the browser trusts. WebAuthn will not run over plain HTTP (except on ``localhost`` during development).

Once is configured go to: https://yoursite/yourApp/my_keys  to register your keys. 

Install webauth dependencies

.. code:: python
   pip install webauthn


settings.py
-----------

.. code:: python

    USE_WEBAUTHN = True
    WEBAUTHN_RP_NAME = "WebAuthn Login"
    WEBAUTHN_RP_ID = "yourdomain.com"          # may be an internal domain
    WEBAUTHN_ORIGIN = "https://yourdomain.com"


common.py
---------

.. code:: python

    webauthn = None
    if settings.USE_WEBAUTHN:
        # Import the plugin only when the feature is enabled
        from py4web.utils.auth_plugins.webauthn_plugin import WebAuthnPlugin

        # Create the global plugin instance
        webauthn = WebAuthnPlugin(
            auth,                              # the auth object
            session,                           # the session object
            rp_name=settings.WEBAUTHN_RP_NAME,
            rp_id=settings.WEBAUTHN_RP_ID,
            origin=settings.WEBAUTHN_ORIGIN,
        )


controller.py
-------------

.. code:: python

    # --- WebAuthn section ---

    @action("auth2/webauthn/<path:path>/", method=["GET", "POST"])
    @action.uses(session, db)  # No auth required here; the plugin handles it internally
    def webauthn_router(path=None):
        """
        Router for every WebAuthn plugin action.
        The request is delegated to the plugin instance.
        """
        # If the plugin is not enabled in settings, return 404
        if not webauthn:
            raise HTTP(404, "WebAuthn is not enabled in this application.")

        try:
            # The plugin already holds a reference to `auth`, so it knows
            # whether a user is currently logged in.
            return webauthn.handle_request(path)
        except HTTP as e:
            # Surface HTTP errors raised by the plugin as JSON
            return {"error": str(e.body)}

    # --- Application pages that use the plugin ---

    @action("auth2/login")
    @action.uses("webauthn_login.html", session, db, auth, url_signer)
    def login():
        my_keys_url = URL('auth2/webauthn', signer=url_signer)
        # Flag passed to the template so it knows whether to show the WebAuthn UI
        return dict(use_webauthn=bool(webauthn), my_keys_url=my_keys_url)

    @action("my_keys")
    @action.uses("my_keys.html", session, db, auth.user)
    def profile():
        # Same flag is forwarded to the profile page
        return dict(use_webauthn=bool(webauthn))


Templates
---------

Two templates are needed. Add them under the ``templates`` folder.

templates/webauthn_login.html
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code:: html

    [[extend 'layout.html']]

    [[if use_webauthn:]]
    <hr>
    <h3>Or sign in with your security key</h3>

    <div class="field">
        <label class="label">Email</label>
        <div class="control">
            <input class="input" type="email" id="webauthn-email" placeholder="Your registered email">
        </div>
    </div>

    <div class="field">
        <div class="control">
            <button class="button is-link" id="btn-login">Log in with passkey</button>
        </div>
    </div>

    <p id="status" class="has-text-info mt-2"></p>

    <script>

        function bufferDecode(value) {
            const padding = '='.repeat((4 - value.length % 4) % 4);
            const base64 = (value + padding).replace(/\-/g, '+').replace(/_/g, '/');
            const rawData = atob(base64);
            const outputArray = new Uint8Array(rawData.length);
            for (let i = 0; i < rawData.length; ++i) {
                outputArray[i] = rawData.charCodeAt(i);
            }
            return outputArray;
        }

        function bufferEncode(value) {
            return btoa(String.fromCharCode.apply(null, new Uint8Array(value)))
                .replace(/\+/g, '-')
                .replace(/\//g, '_')
                .replace(/=/g, '');
        }

        const loginButton = document.getElementById('btn-login');

        if (loginButton) {
            loginButton.addEventListener('click', async () => {
                const statusEl = document.getElementById('status');
                if (!statusEl) {
                    console.error("Element #status not found.");
                    return;
                }

                statusEl.innerText = "Signing in...";
                const email = document.getElementById('webauthn-email').value;
                if (!email) {
                    statusEl.innerText = "Please enter your email.";
                    return;
                }

                const resp = await fetch('[[=URL("auth2/webauthn/login_begin")]]', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({email: email})
                });

                let options;
                try {
                    options = await resp.json();
                } catch (e) {
                    statusEl.innerText = "Communication error.";
                    return;
                }

                if (options.error) {
                    statusEl.innerText = `Error: ${options.error}`;
                    return;
                }

                options.challenge = bufferDecode(options.challenge);
                if (options.allowCredentials) {
                    for (let cred of options.allowCredentials) {
                        cred.id = bufferDecode(cred.id);
                    }
                }

                let assertion;
                try {
                    statusEl.innerText = "Please touch your security key...";
                    assertion = await navigator.credentials.get({publicKey: options});
                } catch (e) {
                    console.log(e.message)
                    statusEl.innerText = "Unable to log in.";
                    return;
                }

                const assertionForServer = {
                    id: assertion.id,
                    rawId: bufferEncode(assertion.rawId),
                    type: assertion.type,
                    response: {
                        authenticatorData: bufferEncode(assertion.response.authenticatorData),
                        clientDataJSON: bufferEncode(assertion.response.clientDataJSON),
                        signature: bufferEncode(assertion.response.signature),
                        userHandle: assertion.response.userHandle ? bufferEncode(assertion.response.userHandle) : null,
                    },
                };

                const verificationResp = await fetch('[[=URL("auth2/webauthn/login_complete")]]', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(assertionForServer),
                });

                const verificationJSON = await verificationResp.json();
                if (verificationJSON && verificationJSON.verified) {
                    statusEl.innerText = "🔓 Login successful. Redirecting...";
                    window.location.href = verificationJSON.redirect_url;
                } else {
                    statusEl.innerText = `❌ Could not sign in: ${verificationJSON.error || 'Unknown error'}`;
                }
            });
        }
    </script>
    [[pass]]


templates/my_keys.html
~~~~~~~~~~~~~~~~~~~~~~

.. code:: html

    [[extend 'layout.html']]

    <div class="section">
        <h1 class="title">My Profile</h1>
        <p>Welcome, [[=globals().get('user',{}).get('email')]]</p>

        <div class="box mt-5">
            <h2 class="subtitle">Passkeys &mdash; hardware keys</h2>
            <!-- The management UI is loaded here via fetch -->
            <div id="webauthn-management">Loading...</div>
        </div>
    </div>

    <!-- Script that loads the manager and handles registration/removal -->
    <script>
        // --- Helper functions ---
        function bufferDecode(value) {
            return Uint8Array.from(atob(value.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
        }
        function bufferEncode(value) {
            return btoa(String.fromCharCode.apply(null, new Uint8Array(value)))
                .replace(/\+/g, '-')
                .replace(/\//g, '_')
                .replace(/=/g, '');
        }

        // Note: `statusEl` is looked up on demand inside each handler,
        // because it is part of the HTML injected by loadManagementUI().

        // --- Management logic (registration and removal) ---

        async function loadManagementUI() {
            try {
                const resp = await fetch('[[=URL("auth2/webauthn/manage")]]');
                if (!resp.ok) throw new Error("Could not load the management UI.");

                const html = await resp.text();
                document.getElementById('webauthn-management').innerHTML = html;

                const registerBtn = document.getElementById('btn-register');
                if (registerBtn) {
                    registerBtn.addEventListener('click', registerCredential);
                }
            } catch (e) {
                document.getElementById('webauthn-management').innerHTML = `<p class="has-text-danger">${e}</p>`;
            }
        }

        async function registerCredential() {
            // Resolved on demand because the element is injected dynamically.
            const statusEl = document.getElementById('status');
            if (!statusEl) return;

            statusEl.innerText = "Starting registration...";

            const resp = await fetch('[[=URL("auth2/webauthn/register_begin")]]', { method: 'POST' });
            let options = await resp.json();

            if (options.error) {
                statusEl.innerText = `Server error: ${options.error}`;
                return;
            }

            options.challenge = bufferDecode(options.challenge);
            options.user.id = bufferDecode(options.user.id);
            if (options.excludeCredentials) {
                for (let cred of options.excludeCredentials) {
                    cred.id = bufferDecode(cred.id);
                }
            }

            let credential;
            try {
                credential = await navigator.credentials.create({ publicKey: options });
            } catch (e) {
                statusEl.innerText = `Could not create the credential: ${e.message}`;
                return;
            }

            const keyName = prompt("Give this new key a name (e.g. 'My home YubiKey'):", "YubiKey");
            if (!keyName) {
                statusEl.innerText = "Registration cancelled.";
                return;
            }

            const credentialForServer = {
                id: credential.id, rawId: bufferEncode(credential.rawId), type: credential.type,
                response: {
                    attestationObject: bufferEncode(credential.response.attestationObject),
                    clientDataJSON: bufferEncode(credential.response.clientDataJSON),
                },
                name: keyName,
            };

            const verificationResp = await fetch('[[=URL("auth2/webauthn/register_complete")]]', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(credentialForServer),
            });

            const verificationJSON = await verificationResp.json();
            if (verificationJSON && verificationJSON.verified) {
                statusEl.innerText = "✅ Key successfully registered!";
                loadManagementUI();
            } else {
                statusEl.innerText = `❌ Could not register the key: ${verificationJSON.error || 'Unknown error'}`;
            }
        }

        async function deleteCredential(id) {
            const statusEl = document.getElementById('status');
            if (!statusEl) return;

            if (!confirm("Are you sure you want to delete this key? This action cannot be undone.")) return;

            statusEl.innerText = "Deleting key...";
            await fetch('[[=URL("auth2/webauthn/delete")]]', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: id })
            });
            statusEl.innerText = "Key deleted.";
            loadManagementUI();
        }

        document.addEventListener('DOMContentLoaded', loadManagementUI);

    </script>


templates/auth.html
~~~~~~~~~~~~~~~~~~~

Add a button that redirects the user to the passkey login page:

.. code:: html

    [[extend 'layout.html']]
    [[form.structure.append(A("Log in with passkey", _class="button is-light", _href=URL("auth2/login"))) ]]

    [[=form]]



Auth API Plugins
~~~~~~~~~~~~~~~~

There are two types of web APIs, those called by the browser for example by a single page web app,
and those designed to be called by a different kind of program. Both of them may need to support
authentication. The distinction is important because, in the case of the browser, there is no need
to manage any authentication token as the browser already provides cookies and py4web uses
cookies to handle sessions. If the user operating the browser is logged-in, when an API is called,
the corresponding action already knows who the user is. No additional logic is necessary.
In this case there there is no need for any kind of additional API token which would only diminish
the security provided by the cookie based session token.

When the API is to be accessed by a different program (for example a script) the story is different.
There is no session and we do not want to ask the user for the password every time.
The standard way to authenticate in this case is by issuing the user an API token, aka a string, 
which, when presented along with API request allows py4web to recognize the identity of the caller.
This is also referred to as "Authentication bearer".

Py4web provides a plugin system that gives you a lot of flexibility but it also provides
two practical plugins that are sufficient in most cases. The two plugins are called: 
SimpleTokenPlugin and JwtTokenPlugin. The first one of the two is recommended in most of the cases.

What all plugins have in common:

- They have a way for a user to create a token (a string).
- When an HTTP(S) request reaches an action decorated with
  ``@action.uses(auth)`` or ``@action.uses(auth.user)``, py4web
  identifies the user from the token if it is present, as if the user
  were logged in.

What SimpleTokenPlugin and JwtTokenPlugin have in common:

- When an HTTP(S) request is made, the token must be put in the ``Authorization`` header (``Authorization: Bearer <token>``).
  You will need to create your own plugin if you want to pass it in some other manner.
- Each user can create as many tokens as desired.
- Users can create tokens for other users if the application logic requires/allows it.

Unique features of SimpleTokenPlugin:

- A token is a UUID.
- Tokens can be managed serverside (created, deleted, expired, change expiration).
- Current tokens are stored in a database table.
- The default table associates token with the owner and a textual description.
  Users can nevertheless provide their own table and add any desired metadata to tokens
  which the app can retrieve to distinguish different tokens from the same user.
  This is done by adding fields to the table.
- Under the hood verifying a token requires a database query.

Unique features of JwtTokenPlugin:

- The token is an encrypted and digitally signed dict that stores the user_id and expiration.
- The author of the token can add any metadata to into the token at creation.
- The token is not stored anywhere serverside and there is no database table.
- Tokens can be created (and there is a function to do so) but they cannot be managed.
  The server cannot expire tokens or change expiration. This would require the tokens
  to validated against a database and that is exactly what the JwtTokenPlugin tries to avoid.
- The only way to expire a token is by changing the serverside secret using for validation
  so when a token is expired, all tokens are expired.

SimpleTokenPlugin are the recommended kind of tokens for most applications.
JwtTokenPlugin are valuable when the expiration is short and known in advance and when
avoiding a database lookup is very important, such as for actions that are very fast
and one is willing to sacrifice a bit of security (serverside token expiration capability)
in order to avoid database access.

Example of SimpleTokenPlugin
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

In common.py:

.. code:: python

    from py4web.utils.auth import SimpleTokenPlugin
    simple_token_plugin = SimpleTokenPlugin(auth)
    auth.token_plugins.append(simple_token_plugin)

You can optionally pass ``table=db.mytable`` to use a custom table.
Otherwise the plugin creates and uses a table named
``auth_simple_token``.

In controllers.py

.. code:: python

    @action("test_api")
    @action.uses(auth.user)
    def test_api():
        return {"hello": "world"}   

Users can access this action if via a browser if they are logged in, without the token, of via API by providing a token.

.. code:: bash

    curl http://127.0.0.1:8000/test1/test_api -H "Authorization: Bearer {token}"

In order to create and manage tokens you can use a grid. In controllers.py

.. code:: python

    @action("tokens")
    def _():
       db.auth_simple_token.user_id.default = auth.user_id
       grid = Grid(db.auth_simple_token.user_id==auth.user_id, create=True, deletable=True)
       return dict(grid=grid)


Example of JwtTokenPlugin
^^^^^^^^^^^^^^^^^^^^^^^^^

In common.py:

.. code:: python

    from py4web.utils.auth import JwtTokenPlugin
    jwt_token_plugin = JwtTokenPlugin(auth)
    auth.token_plugins.append(jwt_token_plugin)


In controllers.py it works the same as SimpleTokenPlugin:

.. code:: python

    @action("test_api")
    @action.uses(auth.user)
    def test_api():
        return {"hello": "world"}   

The token is also passed using the same header as in the previous example:

.. code:: bash

    curl http://127.0.0.1:8000/test1/test_api -H "Authorization: Bearer {token}"

While you cannot manage tokens you still need a way to create them. You can create an
action for example that, when called, gives you a new token. In controllers.py

.. code:: python

    @action("make_token")
    @action.uses("generic.html", auth.user)
    def make_token():
         return dict(token=jwt_token_plugin.make(
            auth.current_user, 
            expiration=utcnow()+datetime.timedelta(days=10)))

Example of custom Token Plugin
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

A token plugin is just a class that, given a request, returns an associated user.
For example, here is a dumb and UNSAFE plugin that authorises everyone as
user 1 as long as the ``Authorization`` header is set:

.. code:: python

    from py4web import request

    class MyCustomTokenPlugin:
        def get_user(self):
            authorization = request.headers.get("Authorization")
            if authorization:
                return db.auth_user(1)
            return None

    auth.token_plugins.append(MyCustomTokenPlugin())


Authorization using Tags
------------------------

As already mentioned, authorization is the process of verifying what specific
applications, files, and data a user has access to. This is accomplished
in py4web using ``Tags``, that we've already discovered on :ref:`Tagging records`
in the DAL chapter.


Tags and Permissions
~~~~~~~~~~~~~~~~~~~~

Py4web provides a general purpose tagging
mechanism that allows the developer to tag any record of any table,
check for the existence of tags, as well as checking for records
containing a tag. Group membership can be thought of a type of tag that
we apply to users. Permissions can also be tags. Developers are free to
create their own logic on top of the tagging system.

.. note::

   Py4web does not have the concept of groups as web2py does. Experience
   showed that while that mechanism is powerful it suffers from two
   problems: it is overkill for most apps, and it is not flexible enough
   for very complex apps. 

To use the tagging system you first need to import the Tags module
from ``pydal.tools``. Then create a Tags object to tag a table:

.. code:: python

   from pydal.tools.tags import Tags
   groups = Tags(db.auth_user, 'groups')

The tail_name parameter is optional and if not specified the 'default' 
value will be used. If you look at the database level, a new table will
be created with a name equals to ``tagged_db + '_tag_' + tail_name``,
in this case ``auth_user_tag_groups``:

.. image:: images/tags_db.png


Then you can add one or more tags to records of the table as well as
remove existing tags:

.. code:: python

   groups.add(user.id, 'manager')
   groups.add(user.id, ['dancer', 'teacher'])
   groups.remove(user.id, 'dancer')

On the ``auth_user_tagged_groups`` this will produce two records
with different groups assigned to the same user.id (the "Record ID" field):

.. image:: images/tags2.png

Slashes at the
beginning or the end of a tag are optional. All other chars are allowed
on equal footing.

A common use case is **group based access control**. Here the developer
first checks if a user is a member of the ``'manager'`` group, if the
user is not a manager (or no one is logged in) py4web redirects to the
``'not authorized url'``. Else the user is in the correct group and then
py4web displays ‘hello manager’:

.. code:: python

   @action('index')
   @action.uses(auth.user)
   def index():
       if not 'manager' in groups.get(auth.get_user()['id']):
           redirect(URL('not_authorized'))
       return 'hello manager'

Here the developer queries the db for all records having the desired
tag(s):

.. code:: python

   @action('find_by_tag/{group_name}')
   @action.uses(db)
   def find(group_name):
       users = db(groups.find([group_name])).select(orderby=db.auth_user.first_name | db.auth_user.last_name)
       return {'users': users}

We've already seen a simple ``requires_membership`` fixture on :ref:`The Condition fixture`. It
enables the following syntax:

.. code:: python

   groups = Tags(db.auth_user)

   class requires_membership(Fixture):
       def __init__(self, group):
           self.__prerequisites__ = [auth.user] # you must have a user before you can check
           self.group  = group # store the group when action defined
       def on_request(self, context): # will be called if the action is called
           if self.group not in groups.get(auth.user_id):
               raise HTTP(401) # check and do something

   @action('index')
   @action.uses(requires_membership('teacher'))
   def index():
       return 'hello teacher'


We leave it to you as an exercise to create a fixture ``has_membership``
to enable the following syntax:

.. code:: python

   @action('index')
   @action.uses(has_membership(groups, 'teacher'))
   def index():
       return 'hello teacher'

**Important:** ``Tags`` are automatically hierarchical. For example, if
a user has a group tag ‘teacher/high-school/physics’, then all the
following searches will return the user:

-  ``groups.find('teacher/high-school/physics')``
-  ``groups.find('teacher/high-school')``
-  ``groups.find('teacher')``

This means that slashes have a special meaning for tags. 

Multiple Tags objects
~~~~~~~~~~~~~~~~~~~~~

.. note::
   One table can have multiple associated ``Tags`` objects. The
   name 'groups' here is completely arbitrary but has a specific semantic
   meaning. Different ``Tags`` objects are independent to each other. The
   limit to their use is your creativity.

For example you could create a table ``auth_group``:

.. code:: python

   db.define_table('auth_group', Field('name'), Field('description'))

and two Tags attached to it:

.. code:: python

   groups = Tags(db.auth_user)
   permissions = Tags(db.auth_groups)

Then create a 'zapper' record in ``auth_group``, give it a permission, and make a user member
of the group:

.. code:: python

   zap_id = db.auth_group.insert(name='zapper', description='can zap database')
   permissions.add(zap_id, 'zap database')
   groups.add(user.id, 'zapper')

And you can check for a user permission via an explicit join:

.. code:: python

   @action('zap')
   @action.uses(auth.user)
   def zap():
       user = auth.get_user()
       permission = 'zap database'
       if db(permissions.find(permission))(
             db.auth_group.name.belongs(groups.get(user['id']))
             ).count():
           # zap db
           return 'database zapped'
       else:
           return 'you do not belong to any group with permission to zap db'

Notice here ``permissions.find(permission)`` generates a query for all
groups with the permission and we further filter those groups for those
the current user is member of. We count them and if we find any, then
the user has the permission.

User Impersonation
~~~~~~~~~~~~~~~~~~

Auth provides API that allow you to impersonate another user.
Here is an example of an action to start impersonating and stop impersonating another user.

.. code:: python

   @action("impersonate/{user_id:int}", method="GET")
   @action.uses(auth.user)
   def start_impersonating(user_id):
       if (not auth.is_impersonating() and
           user_id and
           user_id != auth.user_id and
           db(db.auth_user.id==user_id).count()):
           auth.start_impersonating(user_id, URL("index"))
       raise HTTP(404)

    @action("stop_impersonating", method="GET")
    @action.uses(auth)
    def stop_impersonating():
       if auth and auth.is_impersonating():
           auth.stop_impersonating(URL("index"))
       redirect(URL("index"))

