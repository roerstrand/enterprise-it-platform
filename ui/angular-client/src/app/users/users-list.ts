import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatTableModule } from '@angular/material/table';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatSelect, MatSelectModule } from '@angular/material/select';
import { UserService } from './user.service';
import { User } from './user';
import { Role } from '../auth/current-user';
import { AuthService } from '../auth/auth.service';
import { GlassCardDirective } from '../shared/glass-card/glass-card.directive';

@Component({
    selector: 'app-users-list',
    imports: [FormsModule, MatTableModule, MatProgressSpinnerModule, GlassCardDirective, MatButtonModule, MatCardModule, MatIconModule, MatSelectModule],
    templateUrl: './users-list.html',
    styleUrl: './users-list.scss'
})

export class UsersList implements OnInit {
    protected readonly users = signal<User[]>([]);
    protected readonly loading = signal(true);
    protected readonly loadFailed = signal(false);
    protected readonly roles: Role[] = ['admin', 'operator', 'viewer'];
    protected readonly error = signal<string | null>(null);

    constructor(private userService: UserService, protected authService: AuthService) {}

    protected get displayedColumns(): string[] {
        // Admin ser en extra kolumn för att kunna ändra andra användares roll
        return this.authService.isAdmin() ? ['id', 'name', 'email', 'role'] : ['id', 'name', 'email', 'role_readonly'];
    }

    ngOnInit(): void {
        this.loadUsers();
    }

    protected loadUsers(): void {
        this.userService.list().subscribe({
            next: (users) => {
                this.users.set(users);
                this.loadFailed.set(false);
                this.loading.set(false);
            },
            error: () => {
                this.loadFailed.set(true);
                this.loading.set(false);
            }
        });
    }

    protected onRoleChange(user: User, role: Role, roleSelect: MatSelect): void {
        this.error.set(null);
        if (!confirm(`Change the role of ${user.name} to ${role}?`)) {
            roleSelect.value = user.role;
            return;
        }
        this.userService.updateRole(user.id, role).subscribe({
            next: () => this.loadUsers(),
            error: () => {
                roleSelect.value = user.role;
                this.error.set(`Could not change the role of ${user.name}. The role is unchanged.`);
            },
        });
    }
}
