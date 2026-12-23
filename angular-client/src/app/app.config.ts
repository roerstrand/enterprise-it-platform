import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter } from '@angular/router';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { provideAnimationsAsync } from '@angular/platform-browser/animations/async';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import { ErrorStateMatcher, MAT_DATE_LOCALE, provideNativeDateAdapter } from '@angular/material/core';

import { routes } from './app.routes';
import { TouchedErrorStateMatcher } from './shared/forms/touched-error-state-matcher';
import { authInterceptor } from './auth/auth.interceptor';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes),
    // authInterceptor lägger på Authorization-header på alla anrop och loggar ut vid 401
    provideHttpClient(withInterceptors([authInterceptor])),
    // Utan denna: inga ripple-effekter på knappar, inga mjuka övergångar i Material-komponenter -
    // allt känns "dött" trots att CSS-hover finns, eftersom Material internt kräver Angulars animationsmotor
    provideAnimationsAsync(),
    // floatLabel: 'always' - labeln ligger alltid som en liten rubrik ovanför fältet,
    // istället för Materials default där en tom/ofokuserad ruta visar labeln stor och
    // centrerad (som ser ut som placeholder-text). Satt en gång globalt här istället
    // för som attribut på varje enskilt <mat-form-field> i varje formulär.
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { floatLabel: 'always', subscriptSizing: 'dynamic' } },
    { provide: ErrorStateMatcher, useClass: TouchedErrorStateMatcher },
    // MatDatepicker kräver en DateAdapter - native = vanliga JS Date-objekt, inget extra bibliotek.
    // MAT_DATE_LOCALE styr visat datumformat; native <input type="date"> följer istället
    // webbläsarens/OS:ets språk (svenska här) och går inte att styra från appen.
    provideNativeDateAdapter(),
    { provide: MAT_DATE_LOCALE, useValue: 'en-US' }
  ]
};
