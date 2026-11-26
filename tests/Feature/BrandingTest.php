<?php

declare(strict_types=1);

test('the application uses the Fixora brand', function () {
    expect(config('app.name'))->toBe('Fixora');

    $this->get('/')
        ->assertOk()
        ->assertSee('Fixora')
        ->assertSee('AI-powered civic intelligence and problem-solving platform');
});
