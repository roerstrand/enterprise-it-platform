import { Routes } from '@angular/router';
import { UsersList } from './users/users-list';
import { CisList } from './cis/cis-list';
import { IncidentsList } from './incidents/incidents-list';
import { IncidentDetail } from './incidents/incident-detail/incident-detail';
import { CiDetailPage } from './cis/ci-detail/ci-detail';
import { ChangesList } from './changes/changes-list';
import { ChangeDetailPage } from './changes/change-detail/change-detail';
import { Login } from './auth/login/login';
import { Register } from './auth/register/register';
import { Dashboard } from './dashboard/dashboard';
import { AuditLog } from './audit/audit-log';
import { HelpPage } from './help/help-page';
import { authGuard, adminGuard } from './auth/auth.guard';

export const routes: Routes = [
    { path: 'login', title: 'Log in – Enterprise IT Platform', component: Login },
    { path: 'register', title: 'Create account – Enterprise IT Platform', component: Register },
    { path: 'dashboard', title: 'Dashboard – Enterprise IT Platform', component: Dashboard, canActivate: [authGuard] },
    { path: 'users', title: 'Users – Enterprise IT Platform', component: UsersList, canActivate: [adminGuard] },
    { path: 'cis', title: 'Configuration items – Enterprise IT Platform', component: CisList, canActivate: [authGuard] },
    { path: 'configuration-items/:id', title: 'Configuration item details – Enterprise IT Platform', component: CiDetailPage, canActivate: [authGuard] },
    { path: 'incidents', title: 'Incidents – Enterprise IT Platform', component: IncidentsList, canActivate: [authGuard] },
    { path: 'incidents/:id', title: 'Incident details – Enterprise IT Platform', component: IncidentDetail, canActivate: [authGuard] },
    { path: 'changes', title: 'Changes – Enterprise IT Platform', component: ChangesList, canActivate: [authGuard] },
    { path: 'changes/:id', title: 'Change details – Enterprise IT Platform', component: ChangeDetailPage, canActivate: [authGuard] },
    { path: 'audit', title: 'Audit log – Enterprise IT Platform', component: AuditLog, canActivate: [adminGuard] },
    { path: 'help', title: 'Help – Enterprise IT Platform', component: HelpPage },
    { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
];
