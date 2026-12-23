import { Component } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCalendarHeader } from '@angular/material/datepicker';
import { MatIconModule } from '@angular/material/icon';

@Component({
    selector: 'app-calendar-header',
    imports: [MatButtonModule, MatIconModule],
    templateUrl: './calendar-header.html',
    styleUrl: './calendar-header.scss',
})
export class CalendarHeader extends MatCalendarHeader<Date> {}
